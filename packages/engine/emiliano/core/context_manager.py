"""
Context Window Manager for Emiliano.
Manages conversation history truncation to fit within model context limits.
Prevents context overflow and ensures long conversations remain functional.
"""

from __future__ import annotations

import importlib.util
import os
from typing import Dict, List, Optional
from enum import Enum

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger("emiliano")


def _litellm_tokenizers_dir() -> Optional[str]:
    """Folder of tiktoken encodings bundled with litellm, found without importing litellm."""
    spec = importlib.util.find_spec("litellm")
    for root in (spec.submodule_search_locations or []) if spec else []:
        path = os.path.join(root, "litellm_core_utils", "tokenizers")
        if os.path.isdir(path):
            return path
    return None


class TruncationStrategy(str, Enum):
    """Strategy for truncating conversation history."""
    SLIDING_WINDOW = "sliding_window"  # Keep most recent N messages
    SUMMARIZE_OLD = "summarize_old"     # Summarize dropped messages (future)
    DROP_MIDDLE = "drop_middle"         # Keep first + last, drop middle


# Model-specific context window limits (in tokens)
# Conservative estimates to account for system prompts and safety margin
MODEL_CONTEXT_LIMITS = {
    # Claude models
    "claude-3-7-sonnet": 180000,
    "claude-3-5-sonnet": 180000,
    "claude-3-opus": 180000,
    "claude-3-sonnet": 180000,
    "claude-3-haiku": 180000,
    "claude-2.1": 180000,
    "claude-2": 90000,
    "claude-instant": 90000,

    # OpenAI models
    "gpt-4-turbo": 120000,
    "gpt-4": 7000,
    "gpt-3.5-turbo": 15000,
    "gpt-3.5-turbo-16k": 15000,
    "o1-preview": 120000,
    "o1-mini": 120000,

    # Gemini models
    "gemini-2.0-flash": 900000,
    "gemini-1.5-pro": 900000,
    "gemini-1.5-flash": 900000,
    "gemini-pro": 30000,

    # DeepSeek models
    "deepseek-chat": 60000,
    "deepseek-coder": 60000,

    # Local models (conservative estimates)
    "qwen2.5-coder": 30000,
    "codestral": 30000,
    "mistral": 7000,
    "llama3": 7000,
    "llama3.1": 120000,
    "llama3.2": 120000,

    # Default fallback
    "default": 7000,
}


class ContextWindowManager:
    """
    Manages conversation history to prevent context window overflow.

    Features:
    - Token-aware truncation
    - Model-specific context limits
    - Multiple truncation strategies
    - Preserves system messages
    - Detailed logging
    """

    def __init__(
        self,
        max_tokens: Optional[int] = None,
        strategy: TruncationStrategy = TruncationStrategy.SLIDING_WINDOW,
        reserve_tokens: int = 2000,  # Reserve for response
        safety_margin: float = 0.85,  # Use 85% of context window
    ):
        """
        Initialize context window manager.

        Args:
            max_tokens: Maximum tokens (if None, inferred from model)
            strategy: Truncation strategy to use
            reserve_tokens: Tokens to reserve for model response
            safety_margin: Fraction of context window to use (0.0-1.0)
        """
        self.max_tokens = max_tokens
        self.strategy = strategy
        self.reserve_tokens = reserve_tokens
        self.safety_margin = safety_margin
        self.ollama_num_ctx: Optional[int] = None  # window requested from Ollama (models.ollama_num_ctx)
        self._tiktoken_encoder = None
        self._encoder_unavailable = False  # set once loading failed, so it is not retried per call

    def _get_encoder(self):
        """Lazy-load the cl100k_base encoder, or None to estimate from characters.
        tiktoken downloads the encoding on first use; litellm ships a copy, so point tiktoken's cache
        at it to work offline. Locating litellm does not import it (that takes ~15 s)."""
        if self._tiktoken_encoder is None and not self._encoder_unavailable:
            try:
                bundled = _litellm_tokenizers_dir()
                if bundled and "TIKTOKEN_CACHE_DIR" not in os.environ:
                    os.environ["TIKTOKEN_CACHE_DIR"] = bundled  # what importing litellm would set too
                import tiktoken
                self._tiktoken_encoder = tiktoken.get_encoding("cl100k_base")
            except Exception as e:  # not installed, or offline with no cached encoding
                logger.warning(f"No tokenizer available ({e}). Using character-based estimation (less accurate).")
                self._encoder_unavailable = True
        return self._tiktoken_encoder

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count tokens for

        Returns:
            Estimated token count
        """
        encoder = self._get_encoder()
        if encoder:
            return len(encoder.encode(text))
        else:
            # Fallback: rough estimate (1 token ≈ 4 characters for English)
            return len(text) // 4

    def count_message_tokens(self, message: Dict[str, str]) -> int:
        """
        Count tokens in a single message.

        Args:
            message: Message dict with 'role' and 'content'

        Returns:
            Token count including message formatting overhead
        """
        # Account for message formatting tokens
        # Format: <role>\n<content>\n
        overhead = 4  # Approximate overhead per message
        content = message.get("content", "")
        role = message.get("role", "")
        return self.count_tokens(content) + self.count_tokens(role) + overhead

    def count_messages_tokens(self, messages: List[Dict[str, str]]) -> int:
        """
        Count total tokens in message list.

        Args:
            messages: List of message dicts

        Returns:
            Total token count
        """
        return sum(self.count_message_tokens(msg) for msg in messages)

    def get_model_context_limit(self, model_id: str) -> int:
        """
        Get context window limit for a specific model.

        Args:
            model_id: Model identifier (e.g., "anthropic/claude-3-7-sonnet")

        Returns:
            Context limit in tokens
        """
        if self.max_tokens:
            return self.max_tokens

        # Ollama runs a model with the window it is asked for, whatever the model could support
        if self.ollama_num_ctx and model_id.startswith("ollama/"):
            return self.ollama_num_ctx

        # Extract model name from provider-qualified ID
        model_name = model_id.split("/")[-1].lower()

        # Try exact match first
        if model_name in MODEL_CONTEXT_LIMITS:
            return MODEL_CONTEXT_LIMITS[model_name]

        # Try partial match (e.g., "claude-3-7-sonnet-20250219" → "claude-3-7-sonnet")
        for key in MODEL_CONTEXT_LIMITS:
            if key in model_name or model_name.startswith(key):
                return MODEL_CONTEXT_LIMITS[key]

        # Default fallback
        logger.warning(f"Unknown model '{model_id}', using default context limit of {MODEL_CONTEXT_LIMITS['default']} tokens")
        return MODEL_CONTEXT_LIMITS["default"]

    def truncate_history(
        self,
        messages: List[Dict[str, str]],
        model_id: str,
    ) -> tuple[List[Dict[str, str]], Dict[str, any]]:
        """
        Truncate conversation history to fit within model's context window.

        Args:
            messages: Full conversation history
            model_id: Model identifier

        Returns:
            Tuple of (truncated_messages, metadata)
            metadata includes: original_count, truncated_count, tokens_saved, was_truncated
        """
        if not messages:
            return messages, {
                "original_count": 0,
                "truncated_count": 0,
                "tokens_saved": 0,
                "was_truncated": False,
                "newest_truncated": False,
            }

        # Calculate limits
        context_limit = self.get_model_context_limit(model_id)
        # Never reserve more than a quarter of the window for the reply; a fixed reserve
        # larger than a small window made the budget negative and dropped almost everything
        reserve = min(self.reserve_tokens, context_limit // 4)
        effective_limit = int(context_limit * self.safety_margin) - reserve

        # Count current tokens
        current_tokens = self.count_messages_tokens(messages)

        # No truncation needed
        if current_tokens <= effective_limit:
            logger.debug(
                f"Context OK: {current_tokens}/{effective_limit} tokens "
                f"({len(messages)} messages) for {model_id}"
            )
            return messages, {
                "original_count": len(messages),
                "truncated_count": len(messages),
                "tokens_saved": 0,
                "was_truncated": False,
                "newest_truncated": False,
            }

        # Truncation needed
        logger.info(
            f"Context overflow detected: {current_tokens}/{effective_limit} tokens. "
            f"Truncating {len(messages)} messages..."
        )

        # Apply truncation strategy
        if self.strategy == TruncationStrategy.SLIDING_WINDOW:
            truncated = self._truncate_sliding_window(messages, effective_limit)
        elif self.strategy == TruncationStrategy.DROP_MIDDLE:
            truncated = self._truncate_drop_middle(messages, effective_limit)
        else:
            # Fallback to sliding window
            truncated = self._truncate_sliding_window(messages, effective_limit)

        tokens_after = self.count_messages_tokens(truncated)
        tokens_saved = current_tokens - tokens_after

        # The newest user message must survive: report when it had to be shortened so the
        # caller can warn the user instead of silently replying to a partial prompt.
        newest = next((m for m in reversed(messages) if m.get("role") != "system"), None)
        newest_truncated = newest is not None and not any(
            m is newest or (m.get("role") == newest.get("role") and m.get("content") == newest.get("content"))
            for m in truncated
        )

        logger.info(
            f"Context truncated: {len(messages)} → {len(truncated)} messages, "
            f"{current_tokens} → {tokens_after} tokens (saved {tokens_saved})"
        )
        if newest_truncated:
            logger.warning("Context truncated: the newest user message did not fit and was shortened or dropped.")

        return truncated, {
            "original_count": len(messages),
            "truncated_count": len(truncated),
            "tokens_saved": tokens_saved,
            "was_truncated": True,
            "newest_truncated": newest_truncated,
        }

    # When the newest message alone is larger than the budget, keep at least this much of it
    # (or a quarter of the window, whichever is smaller) rather than dropping it entirely.
    MIN_NEWEST_MESSAGE_TOKENS = 256

    def _truncate_sliding_window(
        self,
        messages: List[Dict[str, str]],
        token_limit: int,
    ) -> List[Dict[str, str]]:
        """
        Sliding window: Keep system messages + the most recent messages that fit.

        The newest non-system message is never dropped. A prompt without the user's latest
        message makes the model reply to nothing (which is how a huge pasted transcript was
        silently answered with a generic greeting). If that message alone exceeds the budget,
        its content is shortened from both ends instead, preserving its role and intent.

        Args:
            messages: Full message history
            token_limit: Maximum tokens allowed

        Returns:
            Truncated message list
        """
        system_messages = [msg for msg in messages if msg.get("role") == "system"]
        other_messages = [msg for msg in messages if msg.get("role") != "system"]

        if not other_messages:
            return self._fit_system_messages(system_messages, token_limit)

        # Leave room for the latest message even when system/persistent context is large.
        newest_reserve = min(self.MIN_NEWEST_MESSAGE_TOKENS, max(1, token_limit // 4))
        system_messages = self._fit_system_messages(
            system_messages, max(0, token_limit - newest_reserve)
        )
        result = system_messages.copy()
        current_tokens = self.count_messages_tokens(result)

        # Reserve the newest message first, truncating only its content when needed.
        newest: Optional[Dict[str, str]] = other_messages[-1]
        remaining = token_limit - current_tokens
        if self.count_message_tokens(newest) > remaining:
            newest = self._truncate_message_content(newest, remaining)
        if newest is not None:
            result.append(newest)
            current_tokens += self.count_message_tokens(newest)

        # Add older messages, newest first, while they fit.
        for msg in reversed(other_messages[:-1]):
            msg_tokens = self.count_message_tokens(msg)
            if current_tokens + msg_tokens <= token_limit:
                result.insert(len(system_messages), msg)
                current_tokens += msg_tokens
            else:
                break

        return result

    def _fit_system_messages(
        self,
        system_messages: List[Dict[str, str]],
        token_limit: int,
    ) -> List[Dict[str, str]]:
        """Keeps system messages in order, shortening the last one that would overflow."""
        kept: List[Dict[str, str]] = []
        used = 0
        for msg in system_messages:
            msg_tokens = self.count_message_tokens(msg)
            if used + msg_tokens <= token_limit:
                kept.append(msg)
                used += msg_tokens
                continue
            shortened = self._truncate_message_content(msg, token_limit - used)
            if shortened is not None:
                kept.append(shortened)
            break
        return kept

    def _truncate_message_content(
        self,
        message: Dict[str, str],
        max_tokens: int,
    ) -> Optional[Dict[str, str]]:
        """
        Returns a copy of message whose content is cut from the middle to fit max_tokens.
        Returns None when not even the message formatting fits.
        """
        if max_tokens <= 0:
            return None
        content = message.get("content", "") or ""
        overhead = self.count_message_tokens({"role": message.get("role", ""), "content": ""})
        budget = max_tokens - overhead
        if budget <= 0:
            return None

        marker = "\n\n[... truncated to fit the model's context window ...]\n\n"
        encoder = self._get_encoder()
        if encoder:
            tokens = encoder.encode(content)
            marker_tokens = encoder.encode(marker)
            if len(tokens) + len(marker_tokens) <= budget:
                return dict(message)
            keep = max(0, budget - len(marker_tokens))
            head = keep // 2
            tail = keep - head
            head_text = encoder.decode(tokens[:head]) if head else ""
            tail_text = encoder.decode(tokens[-tail:]) if tail else ""
            new_content = f"{head_text}{marker}{tail_text}"
        else:
            # Character fallback: about 4 characters per token
            keep_chars = max(0, budget * 4 - len(marker))
            if len(content) <= keep_chars:
                return dict(message)
            head = keep_chars // 2
            tail = keep_chars - head
            new_content = f"{content[:head]}{marker}{content[-tail:] if tail else ''}"

        if not new_content.strip():
            return None
        truncated = dict(message)
        truncated["content"] = new_content
        return truncated

    def _truncate_drop_middle(
        self,
        messages: List[Dict[str, str]],
        token_limit: int,
    ) -> List[Dict[str, str]]:
        """
        Drop middle: Keep system + first few + last few messages.
        Useful for preserving conversation context and recent discussion.

        Args:
            messages: Full message history
            token_limit: Maximum tokens allowed

        Returns:
            Truncated message list
        """
        # Preserve system messages
        system_messages = [msg for msg in messages if msg.get("role") == "system"]
        other_messages = [msg for msg in messages if msg.get("role") != "system"]

        if len(other_messages) <= 4:
            # Too few messages to drop middle
            return self._truncate_sliding_window(messages, token_limit)

        # Allocate: 50% to first messages, 50% to last messages
        half_limit = (token_limit - self.count_messages_tokens(system_messages)) // 2

        # Collect first messages
        first_messages = []
        first_tokens = 0
        for msg in other_messages[:len(other_messages)//2]:
            msg_tokens = self.count_message_tokens(msg)
            if first_tokens + msg_tokens <= half_limit:
                first_messages.append(msg)
                first_tokens += msg_tokens
            else:
                break

        # Collect last messages
        last_messages = []
        last_tokens = 0
        for msg in reversed(other_messages[len(other_messages)//2:]):
            msg_tokens = self.count_message_tokens(msg)
            if last_tokens + msg_tokens <= half_limit:
                last_messages.insert(0, msg)
                last_tokens += msg_tokens
            else:
                break

        # Add truncation indicator
        if len(first_messages) + len(last_messages) < len(other_messages):
            dropped_count = len(other_messages) - len(first_messages) - len(last_messages)
            truncation_notice = {
                "role": "system",
                "content": f"[Context truncated: {dropped_count} messages omitted from middle of conversation]"
            }
            result = system_messages + first_messages + [truncation_notice] + last_messages
        else:
            result = system_messages + first_messages + last_messages

        return result
