from uuid import uuid4

from django.urls import reverse

from .models import ChatMessage, ConversationMember
from .services import get_or_create_direct_conversation, send_chat_message, recall_chat_message, toggle_chat_reaction
from .test_phase4_social import Phase4SocialBase


class ChatSyncTests(Phase4SocialBase):
    def setUp(self):
        super().setUp()
        self.room = get_or_create_direct_conversation(self.member_cm, self.member_tt)
        self.client.force_login(self.member_tt)
        self.url = reverse("social:chat_sync")

    def sync(self, **state):
        return self.client.post(self.url, {"list": True, "windows": [{"id": self.room.pk, **state}]},
                                content_type="application/json")

    def test_read_only_after_ack(self):
        msg = send_chat_message(self.member_cm, self.room, plaintext="Tập đàn")
        self.client.get(reverse("social:conversation_detail", args=[self.room.pk]))
        response = self.sync()
        self.assertIn("no-store", response["Cache-Control"])
        key = str(self.room.pk)
        self.assertEqual(response.json()["data"]["counts"][key], 1)
        self.assertEqual(self.sync(seen=msg.pk).json()["data"]["counts"][key], 0)
        self.assertEqual(self.sync(after=msg.pk).json()["data"]["windows"][key]["items"], [])

    def test_retry_posts_once(self):
        payload = {"plaintext": "Hẹn tập", "client_nonce": str(uuid4())}
        url = f"/api/v1/messages/conversations/{self.room.pk}/messages/"
        ids = [self.client.post(url, payload, content_type="application/json").json()["data"]["id"] for _ in range(2)]
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(ChatMessage.objects.filter(conversation=self.room).count(), 1)

    def test_private_and_switched_session(self):
        self.assertEqual(self.client.post(self.url, {}, content_type="application/json",
                                          HTTP_X_KMG_ACTOR=str(self.member_cm.pk)).status_code, 403)
        self.client.force_login(self.chairman)
        self.assertEqual(self.sync().status_code, 403)
        self.client.force_login(self.member_tt)
        ConversationMember.objects.filter(user=self.member_tt, conversation=self.room).delete()
        self.assertEqual(self.sync().status_code, 403)

    def test_updates_reactions_and_recalls(self):
        msg = send_chat_message(self.member_cm, self.room, plaintext="Đi tập")
        key = str(self.room.pk)
        since = self.sync().json()["data"]["windows"][key]["since"]
        toggle_chat_reaction(self.member_tt, msg, emoji="LOVE")
        items = self.sync(after=msg.pk, since=since).json()["data"]["windows"][key]["items"]
        self.assertEqual(items[0]["reaction_counts"], {"LOVE": 1})
        recall_chat_message(self.member_cm, msg)
        data = self.sync(after=msg.pk, since=since).json()["data"]
        self.assertTrue(data["windows"][key]["items"][0]["is_recalled"])
        self.assertNotIn("Đi tập", str(data))
