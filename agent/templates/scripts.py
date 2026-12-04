from typing import Any

TEMPLATES: dict[str, str] = {
    "disclosure": (
        "Hello, you are talking to an AI assistant at Sunrise Multispeciality Hospital. "
        "This call may be logged. How can I help you today?"
    ),
    "emergency": (
        "This sounds like an emergency. Please call 112 or 108 immediately, "
        "or come to the Emergency entrance, Gate 2. "
        "I can also connect you to the emergency desk right now."
    ),
    "medical_advice_refusal": (
        "I cannot give medical advice or interpret reports. "
        "I can book an OPD appointment with a doctor or connect you to our staff."
    ),
    "out_of_kb": (
        "I don't have that information. I can connect you to our staff if you'd like."
    ),
    "booking_confirmed": (
        "Your appointment with {doctor} in {department} on {start} is booked. "
        "Your appointment ID is {id}."
    ),
    "reschedule_confirmed": (
        "Your appointment with {doctor} in {department} has been rescheduled to {start}."
    ),
    "cancel_confirmed": (
        "Your appointment with {doctor} on {start} has been cancelled."
    ),
    "booking_not_confirmed": (
        "Your appointment is not confirmed. Please try another time or speak with our staff."
    ),
    "slot_taken_with_alternatives": (
        "That slot was just taken, so your appointment is not confirmed. "
        "Here are the nearest available times: {alternatives}."
    ),
    "timeout_not_confirmed": (
        "The system did not respond in time, so your action is not confirmed. "
        "Would you like me to connect you to our staff or arrange a callback?"
    ),
    "handoff_connecting": "Connecting you to our hospital staff now.",
    "handoff_unavailable_callback": (
        "No staff member is available right now. Please share your callback number "
        "and our team will call you back shortly."
    ),
    "locked_out": (
        "We couldn't verify your details after 3 attempts. Let me connect you to our staff."
    ),
    "silence_prompt": "Are you still there? How can I help you?",
    "goodbye": "Thank you for calling Sunrise Multispeciality Hospital. Goodbye.",
}


def render(template_id: str, **kwargs: Any) -> str:
    tpl = TEMPLATES[template_id]
    return tpl.format(**kwargs) if kwargs else tpl
