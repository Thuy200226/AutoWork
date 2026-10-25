from __future__ import annotations

from uuid import uuid4

from app.core.config import Settings
from app.domain.rules import BUSINESS_FLOW, detect_intent, extract_entities, normalize_text
from app.domain.schemas import (
    BotProfile,
    BusinessFlowStep,
    ChatRequest,
    ChatResponse,
    Intent,
    LeadScore,
)
from app.graph.state import WorkflowState
from app.repositories.audit import AuditLogRepository
from app.services.bot_registry import BotRegistryService
from app.services.guardrails import GuardrailService
from app.services.handoff import HandoffService
from app.services.lead_scoring import LeadScoringService
from app.services.llm import LLMService
from app.services.memory import MemoryService
from app.services.prompt import PromptBuilder
from app.services.rag import RAGService


class ChatWorkflow:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.bot_registry = BotRegistryService(settings)
        self.guardrails = GuardrailService()
        self.rag = RAGService(settings)
        self.lead_scoring = LeadScoringService()
        self.memory = MemoryService(settings)
        self.prompt_builder = PromptBuilder()
        self.llm = LLMService(settings)
        self.handoff = HandoffService(settings)
        self.audit = AuditLogRepository(settings)
        self._graph = self._build_graph() if settings.enable_langgraph else None

    async def run(self, request: ChatRequest) -> ChatResponse:
        bot_profile = self.bot_registry.get_profile(request.bot_id)
        state: WorkflowState = {
            "request": request,
            "trace_id": str(uuid4()),
            "bot_profile": bot_profile,
        }
        if self._graph is not None:
            final_state = await self._graph.ainvoke(state)
        else:
            final_state = await self._run_sequential(state)
        return final_state["response"]

    def list_bots(self) -> list[BotProfile]:
        return self.bot_registry.list_profiles()

    def get_bot_profile(self, bot_id: str) -> BotProfile:
        return self.bot_registry.get_profile(bot_id)

    async def reindex_knowledge(self, force_rebuild: bool = False):
        return await self.rag.ingest(force_rebuild=force_rebuild)

    def business_flow(self) -> list[BusinessFlowStep]:
        return [
            BusinessFlowStep(order=index + 1, name=name, owner=owner, output=output)
            for index, (name, owner, output) in enumerate(BUSINESS_FLOW)
        ]

    def _build_graph(self):
        try:
            from langgraph.graph import END, StateGraph
        except ImportError:
            return None

        graph = StateGraph(WorkflowState)
        graph.add_node("normalize", self._node_normalize)
        graph.add_node("load_memory", self._node_load_memory)
        graph.add_node("detect_intent", self._node_detect_intent)
        graph.add_node("guard_input", self._node_guard_input)
        graph.add_node("retrieve", self._node_retrieve)
        graph.add_node("score_lead", self._node_score_lead)
        graph.add_node("build_prompt", self._node_build_prompt)
        graph.add_node("generate", self._node_generate)
        graph.add_node("guard_output", self._node_guard_output)
        graph.add_node("decide_handoff", self._node_decide_handoff)
        graph.add_node("build_response", self._node_build_response)
        graph.add_node("persist", self._node_persist)

        graph.set_entry_point("normalize")
        graph.add_edge("normalize", "load_memory")
        graph.add_edge("load_memory", "detect_intent")
        graph.add_edge("detect_intent", "guard_input")
        graph.add_edge("guard_input", "retrieve")
        graph.add_edge("retrieve", "score_lead")
        graph.add_edge("score_lead", "build_prompt")
        graph.add_edge("build_prompt", "generate")
        graph.add_edge("generate", "guard_output")
        graph.add_edge("guard_output", "decide_handoff")
        graph.add_edge("decide_handoff", "build_response")
        graph.add_edge("build_response", "persist")
        graph.add_edge("persist", END)
        return graph.compile()

    async def _run_sequential(self, state: WorkflowState) -> WorkflowState:
        for node in (
            self._node_normalize,
            self._node_load_memory,
            self._node_detect_intent,
            self._node_guard_input,
            self._node_retrieve,
            self._node_score_lead,
            self._node_build_prompt,
            self._node_generate,
            self._node_guard_output,
            self._node_decide_handoff,
            self._node_build_response,
            self._node_persist,
        ):
            update = await node(state)
            state.update(update)
        return state

    async def _node_normalize(self, state: WorkflowState) -> WorkflowState:
        request = state["request"]
        return {"normalized_message": normalize_text(request.message)}

    async def _node_load_memory(self, state: WorkflowState) -> WorkflowState:
        history = await self.memory.load(
            state["request"].conversation_id,
            bot_id=state["bot_profile"].bot_id,
        )
        return {"history": history}

    async def _node_detect_intent(self, state: WorkflowState) -> WorkflowState:
        request = state["request"]
        return {
            "intent": detect_intent(request.message),
            "entities": extract_entities(request.message),
        }

    async def _node_guard_input(self, state: WorkflowState) -> WorkflowState:
        request = state["request"]
        return {"input_guardrail": self.guardrails.inspect_input(request.message)}

    async def _node_retrieve(self, state: WorkflowState) -> WorkflowState:
        if state["input_guardrail"].blocked:
            return {"retrieved_chunks": [], "retrieval_confidence": 0.0}
        chunks, confidence = await self.rag.retrieve(
            state["request"].message,
            state["intent"],
            bot_profile=state["bot_profile"],
        )
        return {"retrieved_chunks": chunks, "retrieval_confidence": confidence}

    async def _node_score_lead(self, state: WorkflowState) -> WorkflowState:
        lead_score = self.lead_scoring.score(
            message=state["request"].message,
            intent=state["intent"],
            entities=state["entities"],
        )
        return {"lead_score": lead_score}

    async def _node_build_prompt(self, state: WorkflowState) -> WorkflowState:
        prompt = self.prompt_builder.build(
            request=state["request"],
            intent=state["intent"],
            entities=state["entities"],
            chunks=state["retrieved_chunks"],
            history=state["history"],
            lead_score=state["lead_score"],
            bot_profile=state["bot_profile"],
        )
        return {"prompt": prompt}

    async def _node_generate(self, state: WorkflowState) -> WorkflowState:
        if state["input_guardrail"].blocked:
            answer = (
                "\u0059\u0065\u0075 \u0063\u0061\u0075 \u006e\u0061\u0079 \u0063\u006f \u0064\u0061\u0075 \u0068\u0069\u0065\u0075 \u0076\u0069 \u0070\u0068\u0061\u006d \u0071\u0075\u0079 \u0074\u0061\u0063 \u0062\u0061\u006f \u006d\u0061\u0074 \u006e\u0065\u006e \u0074\u006f\u0069 \u006b\u0068\u006f\u006e\u0067 \u0074\u0068\u0065 \u0078\u0075 \u006c\u0079 \u0074\u0072\u0075\u0063 \u0074\u0069\u0065\u0070. "
                "\u0054\u006f\u0069 \u0073\u0065 \u0063\u0068\u0075\u0079\u0065\u006e \u0063\u0068\u006f \u006e\u0068\u0061\u006e \u0076\u0069\u0065\u006e \u0070\u0068\u0075 \u0074\u0072\u0061\u0063\u0068 \u006b\u0069\u0065\u006d \u0074\u0072\u0061."
            )
        else:
            answer = await self.llm.generate(
                prompt=state["prompt"],
                request=state["request"],
                chunks=state["retrieved_chunks"],
                confidence=state["retrieval_confidence"],
            )
        return {"draft_answer": answer}

    async def _node_guard_output(self, state: WorkflowState) -> WorkflowState:
        input_guardrail = state["input_guardrail"]
        if input_guardrail.blocked:
            return {"output_guardrail": input_guardrail}

        output_guardrail = self.guardrails.validate_answer(
            answer=state["draft_answer"],
            confidence=state["retrieval_confidence"],
            sources=state["retrieved_chunks"],
            min_confidence=self.settings.min_rag_confidence,
        )
        return {"output_guardrail": output_guardrail}

    async def _node_decide_handoff(self, state: WorkflowState) -> WorkflowState:
        decision = self.handoff.decide(
            intent=state["intent"],
            lead_score=state["lead_score"],
            guardrail=state["output_guardrail"],
            confidence=state["retrieval_confidence"],
        )
        return {"handoff": decision}

    async def _node_build_response(self, state: WorkflowState) -> WorkflowState:
        answer = state["draft_answer"]
        handoff = state["handoff"]
        if handoff.required and "\u0063\u0068\u0075\u0079\u0065\u006e" not in answer.lower():
            answer = f"{answer} \u0054\u006f\u0069 \u0073\u0065 \u0063\u0068\u0075\u0079\u0065\u006e \u0079\u0065\u0075 \u0063\u0061\u0075 \u006e\u0061\u0079 \u0063\u0068\u006f \u006e\u0068\u0061\u006e \u0076\u0069\u0065\u006e \u0070\u0068\u0075 \u0074\u0072\u0061\u0063\u0068."

        next_actions = self._next_actions(
            intent=state["intent"],
            lead_score=state["lead_score"],
            handoff_required=handoff.required,
        )
        response = ChatResponse(
            trace_id=state["trace_id"],
            conversation_id=state["request"].conversation_id,
            answer=answer,
            intent=state["intent"],
            confidence=state["retrieval_confidence"],
            sources=state["retrieved_chunks"],
            lead_score=state["lead_score"],
            handoff=handoff,
            guardrail=state["output_guardrail"],
            next_actions=next_actions,
            metadata={
                "bot_id": state["bot_profile"].bot_id,
                "bot_name": state["bot_profile"].name,
                "bot_domain": state["bot_profile"].domain,
                "entities": state["entities"],
                "llm_provider": self.settings.llm_provider,
                "rag_provider": self.settings.rag_provider,
            },
        )
        return {"response": response}

    async def _node_persist(self, state: WorkflowState) -> WorkflowState:
        request = state["request"]
        response = state["response"]
        bot_id = state["bot_profile"].bot_id
        await self.memory.append(
            request.conversation_id,
            "user",
            request.message,
            bot_id=bot_id,
            metadata={
                "user_id": request.user_id,
                "channel": request.channel.value,
                "request_metadata": request.metadata,
            },
        )
        await self.memory.append(
            request.conversation_id,
            "assistant",
            response.answer,
            bot_id=bot_id,
            metadata={
                "request_user_id": request.user_id,
                "intent": response.intent.value,
                "handoff_required": response.handoff.required,
                "lead_score": response.lead_score.lead_score,
            },
        )
        await self.audit.write_event(request, response)
        return state

    @staticmethod
    def _next_actions(intent: Intent, lead_score: LeadScore, handoff_required: bool) -> list[str]:
        if handoff_required:
            return ["assign_human_agent", "notify_queue_owner"]
        if lead_score.priority in {"hot", "warm"}:
            return ["ask_for_contact", "create_lead"]
        if intent == Intent.unknown:
            return ["ask_clarifying_question"]
        return ["continue_conversation"]
