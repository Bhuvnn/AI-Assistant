"""Seed a few sample messages into the local SQLite memory database.

This script uses the ORM models from backend/memory/models.py as the source of truth
for the conversations/messages schema and inserts a few example messages across
three conversation ids.
"""

from backend.memory.sqlite_db import SessionLocal, init_sqlite_db
from backend.memory.models import Conversation, Message


def seed_messages_for_conversation(db, conversation_id: int, messages: list[tuple[str, str]]) -> int:
    """Insert sample messages for a conversation slot.

    If the requested conversation id already exists, reuse it.
    Otherwise create a new conversation and use its generated id.
    """
    conversation = db.get(Conversation, conversation_id)

    if conversation is None:
        conversation = Conversation(title=f"Seed conversation {conversation_id}")
        db.add(conversation)
        db.flush()

    for role, content in messages:
        db.add(
            Message(
                conversation_id=conversation.id,
                role=role,
                content=content,
            )
        )

    return conversation.id


def main() -> None:
    init_sqlite_db()


    sample_payload = {
        1: [
            ("user", "Hello, this is conversation one."),
            ("assistant", "Got it. Conversation one is ready."),
        ],
        2: [
            ("user", "Hello, this is conversation two."),
            ("assistant", "Got it. Conversation two is ready."),
        ],
        3: [
            ("user", "Hello, this is conversation three."),
            ("assistant", "Got it. Conversation three is ready."),
        ],
    }

    db = SessionLocal()
    try:
        for requested_id, messages in sample_payload.items():
            actual_id = seed_messages_for_conversation(db, requested_id, messages)
            print(f"Inserted messages for conversation {actual_id} (requested slot {requested_id})")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()