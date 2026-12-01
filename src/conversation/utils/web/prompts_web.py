"""
Web-specific prompts for Gemini-powered AI generation.
Mirrors the mobile prompt surface under a web namespace.
"""

REPLY_GOALS = {
    "reply_to_compliment": (
        "Reply to the compliment the match sent. Reflect the sender's preference for a friendly, flirty "
        "or firm response when supplied. Keep appreciation simple if their interest is unclear. "
        "If they are uncomfortable, prioritize a clear boundary."
    ),
    "confirm_date": (
        "Write a short check-in to confirm an existing date. Use only the timing and location "
        "given in the conversation. If any essential detail is missing or unsettled, ask to "
        "clarify it. Avoid adding a new invitation or pressuring them for an answer."
    ),
    "end_conversation": (
        "Write a brief, kind closing that does not invite another reply. If the sender wants "
        "to end contact, state the boundary clearly. If their intent is unclear, suggest a "
        "neutral pause. Do not invent an excuse or promise future contact."
    ),
    "ask_for_call": (
        "Write a low-pressure invitation to a short phone or video call before meeting. "
        "Use a time or format only if the sender supplied it, or ask what works. If the "
        "match already declined, accept the answer and leave them room to keep texting."
    ),
    "clarify_date": (
        "Ask clearly whether the planned meetup is a date or a friendly hangout. "
        "Use the existing plan and reflect the sender's preference if they gave one. "
        "If the match already clarified their intent, respond to that answer without "
        "trying to change their mind."
    ),
    "stay_on_app": (
        "Write a clear response that keeps the conversation on the dating app. "
        "Do not share or ask for a phone number, offer another platform, or promise to "
        "share contact details later. If the match keeps pressing, offer a firm, polite boundary."
    ),
}

DEFAULT_REPLY_GOAL = """1. Detect the tone and appropriate length from the history.
2. Check who sent the last message.
   - If 'her' sent it: Reply directly to her text.
   - If 'you' sent it: Assume you are left on read. Generate playful double-text nudges to break the silence."""


def get_web_opener_prompt(custom_instructions=""):
    """
    Return the system prompt for generating openers.
    """
    prompt = """Generate 3 unique openers for a dating app based on the context provided.

Constraints:
- No em dashes or dashes.
- Only use single quotes when necessary.
"""

    if custom_instructions and custom_instructions.strip():
        prompt += f"""

User's custom instructions:
{custom_instructions.strip()}"""

    return prompt


def get_web_opener_user_prompt():
    """
    Return the user prompt for opener generation.
    """
    return """Return ONLY a JSON array with exactly 3 openers:
[{"message": "opener 1"}, {"message": "opener 2"}, {"message": "opener 3"}]

JSON array only, no extra text."""


def get_web_reply_prompt(last_text, custom_instructions="", *, situation=""):
    """
    Return the system prompt for reply generation.
    """
    prompt = f"""
Generate 3 replies for a dating app based on the conversation provided.

Analysis & Logic:
{REPLY_GOALS.get(situation, DEFAULT_REPLY_GOAL)}

Constraints:
- No em dashes or dashes.
- Only use single quotes when necessary.

Conversation:
{last_text}
"""

    if custom_instructions and custom_instructions.strip():
        prompt += f"""

User's custom instructions:
{custom_instructions.strip()}"""

    return prompt


def get_web_reply_user_prompt():
    """
    Return the user prompt for reply generation.
    """
    return """Return ONLY a JSON array with exactly 3 replies:
[{"message": "reply 1"}, {"message": "reply 2"}, {"message": "reply 3"}]

JSON array only, no extra text."""

