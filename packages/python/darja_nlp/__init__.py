"""darja-nlp-kit: Zero-dependency NLP toolkit for Algerian Darja."""
from .normalizer import normalize, NormalizeOptions
from .arabizi import arabizi_to_arabic, ArabiziOptions
from .stopwords import (
    tokenize,
    remove_stopwords,
    is_stopword,
    get_stopwords,
    TokenizeResult,
    NegationInfo,
)
from .sentiment import analyze_sentiment, SentimentResult, SentimentMode
from .entities import (
    extract_entities,
    get_wilayas,
    get_wilaya_by_code,
    EntitiesResult,
    WilayaEntity,
    PaymentEntity,
    PriceEntity,
    DeliveryEntity,
    DeliveryModeEntity,
    PhoneEntity,
    TelecomOperator,
)
from .quantities import (
    QuantityEntity,
    ProductAttributes,
    extract_quantities,
    extract_product_attributes,
)
from .escalation import (
    detect_escalation,
    EscalationResult,
    EscalationUrgency,
    EscalationReason,
)
from .dialect import detect_dialect, DialectResult, get_dialect_metadata
from .intent import identify_intent, IntentResult, IntentType
from .agent import (
    build_agent_context,
    format_agent_system_prompt,
    get_openai_tool_definitions,
    get_mcp_tool_definitions,
    execute_agent_tool,
    get_few_shot_dialogues,
    DarjaAIAgent,
    AgentReply,
    LLM_PROVIDERS,
)
from .mcp import handle_mcp_message, run_mcp_server
from .cultural import (
    detect_cultural_references,
    get_cultural_data,
    get_slang_data,
    get_memes_data,
    get_franco_darja_data,
    detect_memes,
    detect_franco_darja,
    CulturalMatch,
    CulturalAnalysisResult,
)
from .profanity import (
    detect_profanity,
    is_profane,
    censor_profanity,
    ProfanityResult,
    ProfanityMatch,
)
from .dialogue import (
    respond_to_darja,
    DialogueResponse,
    DialogueStrategy,
)
from .pipeline import (
    DarjaPipeline,
    AnalysisReport,
    analyze,
)
from .classifier import (
    DarjaClassifier,
    ClassificationPrediction,
    EvaluationResult,
)
from .chat import (
    DarjaChat,
    ChatTurnResult,
    ChatMessage,
)
from .rag import (
    DarjaRAG,
    RAGDocument,
    RAGHit,
    search_algerian_knowledge,
)
from .tools_dz import (
    resolve_wilaya,
    estimate_algerian_shipping,
    convert_algerian_currency,
    lookup_algerian_admin_guide,
)
from .benchmark import (
    run_core_nlp_benchmark,
    run_rag_and_tools_benchmark,
    run_llm_comparison_benchmark,
    run_full_benchmark,
)
from .server import start_server

__version__ = '1.0.0'

__all__ = [
    'normalize',
    'NormalizeOptions',
    'arabizi_to_arabic',
    'ArabiziOptions',
    'tokenize',
    'remove_stopwords',
    'is_stopword',
    'get_stopwords',
    'TokenizeResult',
    'NegationInfo',
    'analyze_sentiment',
    'SentimentResult',
    'SentimentMode',
    'extract_entities',
    'get_wilayas',
    'get_wilaya_by_code',
    'EntitiesResult',
    'WilayaEntity',
    'PaymentEntity',
    'PriceEntity',
    'DeliveryEntity',
    'DeliveryModeEntity',
    'PhoneEntity',
    'TelecomOperator',
    'QuantityEntity',
    'ProductAttributes',
    'extract_quantities',
    'extract_product_attributes',
    'detect_escalation',
    'EscalationResult',
    'EscalationUrgency',
    'EscalationReason',
    'detect_dialect',
    'DialectResult',
    'get_dialect_metadata',
    'identify_intent',
    'IntentResult',
    'IntentType',
    'build_agent_context',
    'format_agent_system_prompt',
    'get_openai_tool_definitions',
    'get_mcp_tool_definitions',
    'execute_agent_tool',
    'get_few_shot_dialogues',
    'DarjaAIAgent',
    'AgentReply',
    'LLM_PROVIDERS',
    'handle_mcp_message',
    'run_mcp_server',
    'detect_cultural_references',
    'get_cultural_data',
    'get_slang_data',
    'get_memes_data',
    'get_franco_darja_data',
    'detect_memes',
    'detect_franco_darja',
    'CulturalMatch',
    'CulturalAnalysisResult',
    'detect_profanity',
    'is_profane',
    'censor_profanity',
    'ProfanityResult',
    'ProfanityMatch',
    'respond_to_darja',
    'DialogueResponse',
    'DialogueStrategy',
    'DarjaPipeline',
    'AnalysisReport',
    'analyze',
    'DarjaClassifier',
    'ClassificationPrediction',
    'EvaluationResult',
    'DarjaChat',
    'ChatTurnResult',
    'ChatMessage',
    'DarjaRAG',
    'RAGDocument',
    'RAGHit',
    'search_algerian_knowledge',
    'resolve_wilaya',
    'estimate_algerian_shipping',
    'convert_algerian_currency',
    'lookup_algerian_admin_guide',
    'run_core_nlp_benchmark',
    'run_rag_and_tools_benchmark',
    'run_llm_comparison_benchmark',
    'run_full_benchmark',
    'start_server',
]
