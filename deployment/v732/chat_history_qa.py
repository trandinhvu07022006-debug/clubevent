"""Lật từng trang lịch sử trò chuyện mẫu trên cơ sở dữ liệu kiểm thử đã xác minh."""
import os

import django
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import Client
from django.urls import reverse

from .check_runtime import verify


def main():
    django.setup()
    verify()
    if os.environ["KMG_V732_PROFILE"] != "qa":
        raise RuntimeError("Synthetic QA required")
    from social.crypto import encrypt_message_text, unwrap_dek
    from social.models import ChatMessage
    from social.services import create_custom_conversation

    actor = get_user_model().objects.get(username="thanhvien_daban")
    client = Client(HTTP_HOST="localhost")
    with transaction.atomic():
        client.force_login(actor)
        room = create_custom_conversation(actor, title="Kiểm thử phân trang", member_users=[])
        dek = unwrap_dek(room.encrypted_dek)
        added = 0
        for size in (51, 111, 500, 1000):
            messages = []
            for i in range(added, size):
                nonce, ciphertext = encrypt_message_text(
                    dek=dek, plaintext=f"Phân trang {i}", conversation_id=room.pk, sender_id=actor.pk,
                )
                messages.append(ChatMessage(conversation=room, sender=actor, ciphertext=ciphertext, iv_nonce=nonce))
            ChatMessage.objects.bulk_create(messages, batch_size=100)
            added = size
            state = {"id": room.pk}
            seen = set()
            pages = 0
            while True:
                response = client.post(reverse("social:chat_sync"), {"windows": [state]},
                                       content_type="application/json")
                assert response.status_code == 200
                batch = response.json()["data"]["windows"][str(room.pk)]
                values = {item["text"] for item in batch["items"]}
                assert 0 < len(values) == len(batch["items"]) <= 50 and seen.isdisjoint(values)
                seen.update(values)
                pages += 1
                if not batch["more"]:
                    break
                state["before"] = min(item["id"] for item in batch["items"])
            assert seen == {f"Phân trang {i}" for i in range(size)}
            print(size, "messages,", pages, "pages PASS")
        transaction.set_rollback(True)


if __name__ == "__main__":
    main()
