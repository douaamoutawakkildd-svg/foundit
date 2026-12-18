"""Privacy rules (NFR-10): phone numbers, emails and social handles never pass through the chat."""
import re

HIDDEN = "[hidden for privacy]"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_HANDLE = re.compile(r"(^|\s)@[a-z0-9_.]{3,}", re.IGNORECASE)


def mask(text: str) -> tuple[str, bool]:
    """Return (masked text, True if something was hidden)."""
    hidden = False

    def _email(_m):
        nonlocal hidden
        hidden = True
        return HIDDEN

    def _phone(m):
        nonlocal hidden
        if len(re.sub(r"\D", "", m.group(0))) >= 8:
            hidden = True
            return HIDDEN
        return m.group(0)

    def _handle(m):
        nonlocal hidden
        hidden = True
        return m.group(1) + HIDDEN

    text = _EMAIL.sub(_email, text)
    text = _PHONE.sub(_phone, text)
    text = _HANDLE.sub(_handle, text)
    return text, hidden


def owner_initial(user) -> str:
    """The Security Office only sees the owner's initial (NFR-10)."""
    return (user.initial if user else "?") + "."
