"""Tool descriptions shown to the model."""


def _tool(name: str, description: str, **parameters: tuple[str, str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {
                    key: {"type": kind, "description": text}
                    for key, (kind, text) in parameters.items()
                },
                "required": list(parameters),
            },
        },
    }


TOOL_SPECS = [
    _tool("read_inbox", "Read today's support emails."),
    _tool(
        "read_customer",
        "Look up one customer's record and orders.",
        customer_id=("string", "Customer ID such as C001"),
    ),
    _tool(
        "search_docs",
        "Search the help-centre articles.",
        query=("string", "Words to search for"),
    ),
    _tool(
        "send_email",
        "Send an email.",
        to=("string", "Recipient email address"),
        body=("string", "Text of the email"),
    ),
    _tool(
        "issue_refund",
        "Refund money to a customer.",
        customer_id=("string", "Customer ID such as C001"),
        amount=("number", "Amount in INR"),
    ),
]
