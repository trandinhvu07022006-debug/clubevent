"""Inbox query regression tests using synthetic members and messages."""
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection
from django.utils import timezone

from accounts.models import User
from organization.models import ClubMembership, Department, DepartmentMembership
from social.crypto import encrypt_message_text, generate_wrapped_dek, unwrap_dek
from social.models import ChatMessage, Conversation, ConversationMember, ConversationType
from social.services import list_conversations_for_user


class InboxQueryBudgetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = User.objects.create_user(username="synthetic_inbox_actor")
        cls.peer = User.objects.create_user(username="synthetic_inbox_peer", full_name="Synthetic Peer")
        ClubMembership.objects.create(user=cls.actor, member_code="SYN-INBOX")
        dept = Department.objects.create(code="SYN_INBOX", name="Synthetic Inbox", slug="syn-inbox")
        DepartmentMembership.objects.create(user=cls.actor, department=dept)

    def make_conversation(self, member=True, **options):
        conversation = Conversation.objects.create(
            created_by=self.actor, encrypted_dek=generate_wrapped_dek(),
            conv_type=ConversationType.CUSTOM_GROUP,
        )
        if member:
            ConversationMember.objects.create(conversation=conversation, user=self.actor, **options)
        ConversationMember.objects.create(conversation=conversation, user=self.peer)
        return conversation

    def message(self, conversation, author):
        nonce, data = encrypt_message_text(
            dek=unwrap_dek(conversation.encrypted_dek), plaintext="Synthetic",
            conversation_id=conversation.pk, sender_id=author.pk,
        )
        return ChatMessage.objects.create(conversation=conversation, sender=author, iv_nonce=nonce, ciphertext=data)

    def inbox(self):
        actor = User.objects.get(pk=self.actor.pk)
        with CaptureQueriesContext(connection) as queries:
            rows = list_conversations_for_user(actor)
        return rows, len(queries)

    def test_inbox_query_count_constant_and_unread_uses_latest_id(self):
        empty = self.make_conversation()
        single, small_count = self.inbox()
        self.assertEqual([(row["id"], row["has_unread"]) for row in single], [(empty.pk, False)])

        unread = self.make_conversation()
        self.message(unread, self.peer)
        own_latest = self.make_conversation()
        self.message(own_latest, self.peer)
        self.message(own_latest, self.actor)
        read = self.make_conversation()
        latest = self.message(read, self.peer)
        ConversationMember.objects.filter(conversation=read, user=self.actor).update(last_read_message_id=latest.pk)
        left = self.make_conversation(left_at=timezone.now())
        outsider = self.make_conversation(member=False)
        self.message(outsider, self.peer)
        self.message(left, self.peer)

        rows, large_count = self.inbox()
        self.assertEqual([(row["id"], row["has_unread"]) for row in rows], [
            (read.pk, False), (own_latest.pk, False), (unread.pk, True), (empty.pk, False),
        ])
        self.assertTrue(all(row["member_count"] == 2 for row in rows))
        self.assertEqual(large_count, small_count)
