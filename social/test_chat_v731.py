from unittest.mock import patch

from cryptography.exceptions import InvalidTag
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils import timezone

from . import chat_sync
from .models import ConversationMember
from .services import get_or_create_direct_conversation, send_chat_message
from .test_phase4_social import Phase4SocialBase


class ChatPatchTests(Phase4SocialBase):
    def setUp(self):
        super().setUp()
        self.actor = self.member_cm
        self.client.force_login(self.actor)
        self.peers = [self.member_tt, self.head_cm, self.member_multi]
        self.rooms = [get_or_create_direct_conversation(self.actor, peer) for peer in self.peers]
        self.ids = [r.pk for r in self.rooms]
        self.messages = [
            send_chat_message(peer, room, plaintext=f"Nhịp {i}")
            for i, (peer, room) in enumerate(zip(self.peers, self.rooms))
        ]

    def sync(self, *ids, **state):
        return self.client.post(reverse("social:chat_sync"), {
            "list": True, "windows": [{"id": key, **state} for key in ids]
        }, content_type="application/json")

    def test_restore_reply_is_permission_and_room_scoped(self):
        def preview(message):
            response = self.sync(self.ids[0], after=message.pk, reply=message.pk)
            payload = response.json()["data"]["windows"][str(self.ids[0])]
            self.assertEqual(payload["items"], [])
            return payload["reply"]

        msg = self.messages[0]
        self.assertEqual(preview(msg)["text"], "Nhịp 0")
        self.assertIsNone(preview(self.messages[1]))
        msg.is_recalled = True
        msg.save(update_fields=["is_recalled"])
        self.assertIsNone(preview(msg))
        ConversationMember.objects.filter(conversation=self.rooms[0], user=self.actor).update(left_at=timezone.now())
        self.assertEqual(self.sync(self.ids[0], reply=msg.pk).status_code, 403)

    def check_closed(self):
        out = self.sync(*self.ids)
        self.assertEqual(out.status_code, 200)
        self.assertIn("no-store", out["Cache-Control"])
        data = out.json()["data"]
        a, b, c = map(str, self.ids)
        self.assertEqual(data["windows"][b], {"code": "ROOM_CLOSED"})
        self.assertNotIn(b, data["counts"])
        self.assertNotIn(int(b), [room["id"] for room in data["rooms"]])
        self.assertNotIn("Nhịp 1", str(data))
        for key in [a, c]:
            self.assertEqual(len(data["windows"][key]["items"]), 1)
            self.assertEqual(data["counts"][key], 1)

    def test_closed_and_unknown_rooms_are_indistinguishable(self):
        member = ConversationMember.objects.get(conversation=self.rooms[1], user=self.actor)
        member.left_at = timezone.now()
        member.save()
        self.check_closed()
        for key in [self.ids[1], max(self.ids) + 999]:
            response = self.sync(key, seen=self.messages[1].pk)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json()["error"]["code"], "ROOM_CLOSED")
        member.refresh_from_db()
        self.assertIsNone(member.last_read_message_id)

    def test_late_denial_removes_preview_and_count(self):
        original = chat_sync.list_decrypted_messages

        def read(actor, room, **kwargs):
            if room == self.rooms[1]:
                raise PermissionDenied
            return original(actor, room, **kwargs)

        with patch.object(chat_sync, "list_decrypted_messages", read):
            self.check_closed()

    def test_decryption_failure_keeps_membership(self):
        with patch.object(chat_sync, "list_decrypted_messages", side_effect=InvalidTag):
            data = self.sync(self.ids[0]).json()["data"]
        self.assertIn(str(self.ids[0]), data["counts"])
        self.assertEqual(data["windows"][str(self.ids[0])]["code"], "DECRYPT_FAILED")

    def test_bounded_history_never_marks_read(self):
        key = self.ids[0]
        for i in range(51):
            send_chat_message(self.peers[0], self.rooms[0], plaintext=f"Trang {i}")
        newest = self.sync(key).json()["data"]["windows"][str(key)]
        self.assertTrue(newest["more"])
        self.assertEqual(len(newest["items"]), 50)
        data = self.sync(key, before=newest["items"][0]["id"], seen=self.messages[0].pk).json()["data"]
        self.assertEqual(data["counts"][str(key)], 52)
        older = data["windows"][str(key)]
        self.assertFalse(older["more"])
        self.assertEqual(len(older["items"]), 2)
        self.assertEqual(older["items"][0]["text"], "Nhịp 0")

    def test_invalid_batch(self):
        for ids in [[1, 1], [True], [0], self.ids + [9999]]:
            self.assertEqual(self.sync(*ids).status_code, 400)
