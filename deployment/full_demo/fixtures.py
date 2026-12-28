"""Rotate only the freshly restored synthetic chat fixtures into the GREEN key domain."""
def rotate_fixture_keys():
    from django.test import override_settings
    from django.db import transaction
    from social import crypto
    from social.models import Conversation
    from deployment.presentation.present import config

    with transaction.atomic():
        for thread in Conversation.objects.select_for_update():
            with override_settings(CHAT_MASTER_KEK=config()["chat"]):
                old_key = crypto.unwrap_dek(thread.encrypted_dek)
            thread.encrypted_dek = crypto.generate_wrapped_dek()
            new_key = crypto.unwrap_dek(thread.encrypted_dek)
            for message in thread.messages.all():
                context = dict(conversation_id=thread.pk, sender_id=message.sender_id)
                body = crypto.decrypt_message_text(dek=old_key, iv_nonce=message.iv_nonce,
                                                   ciphertext=message.ciphertext, **context)
                message.iv_nonce, message.ciphertext = crypto.encrypt_message_text(
                    dek=new_key, plaintext=body, **context)
                message.save(update_fields=["iv_nonce", "ciphertext"])
            thread.save(update_fields=["encrypted_dek"])
