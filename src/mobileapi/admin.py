from django.contrib import admin
from django.contrib.auth.models import User
from django.db.models import Exists, Max, OuterRef, Q
from django.utils import timezone
from django.urls import reverse
from django.utils.html import format_html

from conversation.models import (
    ChatCredit,
    DegradationTier,
    DeviceDailyUsage,
    GuestTrial,
    LockedReply,
    MobileAppConfig,
    RecommendedOpener,
)
from mobileapi.models import (
    AssistantReaderConfig,
    MobileCopyEvent,
    MobileGenerationEvent,
    MobileInstallAttributionEvent,
)


@admin.register(AssistantReaderConfig)
class AssistantReaderConfigAdmin(admin.ModelAdmin):
    list_display = ("id", "label", "min_client_version", "max_client_version", "published_at", "created_at")
    list_filter = ("published_at",)
    actions = ("publish_revision", "duplicate_as_draft")
    readonly_fields = ("id", "published_at", "created_at", "schema_guide")
    fieldsets = (
        (None, {"fields": ("id", "label", "min_client_version", "max_client_version", "config", "published_at", "created_at")}),
        ("Schema and allowed settings", {"fields": ("schema_guide",), "classes": ("collapse",)}),
    )

    def get_readonly_fields(self, request, obj=None):
        return self.readonly_fields + (("label", "min_client_version", "max_client_version", "config") if obj and obj.published_at else ())

    def has_delete_permission(self, request, obj=None):
        return False

    def has_publish_permission(self, request):
        return request.user.has_perm("mobileapi.publish_assistantreaderconfig")

    @admin.display(description="Reader configuration reference")
    def schema_guide(self, obj):
        import json
        from .reader_config import CONTRACT
        example = {"apps": {"co.hinge.app": {"enabled": True, "profiles": [{
            "min_version": 1, "max_version": None,
            "aliases": {"composeChatRoot": ["newComposeChatRoot"]},
            "thresholds": {"header_max_bottom": 0.18}}]}}}
        return format_html("<p>Data only. Versions refer to Android version codes. Profiles must not overlap. "
                           "Omitted settings use built-in defaults. Test fictional layouts before publishing. "
                           "To roll back, duplicate an older revision and publish the copy.</p><pre>{}</pre><pre>{}</pre>",
                           json.dumps(example, indent=2), json.dumps(CONTRACT, indent=2))

    @admin.action(description="Publish selected draft revision", permissions=["publish"])
    def publish_revision(self, request, queryset):
        from django.db import transaction
        from django.core.exceptions import ValidationError
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one draft to publish.", level="ERROR")
            return
        with transaction.atomic():
            release = queryset.select_for_update().get()
            if release.published_at:
                self.message_user(request, "This revision is already published. Duplicate it to create a new release.", level="WARNING")
                return
            release.published_at = timezone.now()
            try:
                release.save()
            except ValidationError as error:
                self.message_user(request, str(error), level="ERROR")
                return
            self.log_change(request, release, "Published reader configuration revision.")
        self.message_user(request, f"Published revision {release.pk}. Applicable clients fetch it on their next refresh.")

    @admin.action(description="Duplicate selected revision as a draft (also used for rollback)", permissions=["add"])
    def duplicate_as_draft(self, request, queryset):
        from copy import deepcopy
        from django.http import HttpResponseRedirect
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one revision to duplicate.", level="ERROR")
            return
        source = queryset.get()
        draft = AssistantReaderConfig.objects.create(label=("Copy of " + source.label)[:100],
            min_client_version=source.min_client_version, max_client_version=source.max_client_version,
            config=deepcopy(source.config))
        self.log_addition(request, draft, f"Copied reader revision {source.pk} into a draft.")
        return HttpResponseRedirect(reverse("admin:mobileapi_assistantreaderconfig_change", args=[draft.pk]))


class MobileGuestTrial(GuestTrial):
    class Meta:
        proxy = True
        app_label = "mobileapi"
        verbose_name = "Guest Trial"
        verbose_name_plural = "Guest Trials"


class MobileDeviceDailyUsage(DeviceDailyUsage):
    class Meta:
        proxy = True
        app_label = "mobileapi"
        verbose_name = "Device Daily Usage"
        verbose_name_plural = "Device Daily Usage"


class MobileRecommendedOpener(RecommendedOpener):
    class Meta:
        proxy = True
        app_label = "mobileapi"
        verbose_name = "Recommended Opener"
        verbose_name_plural = "Recommended Openers"


class MobileAppConfigProxy(MobileAppConfig):
    class Meta:
        proxy = True
        app_label = "mobileapi"
        verbose_name = "Mobile App Config"
        verbose_name_plural = "Mobile App Config"


class MobileLockedReply(LockedReply):
    class Meta:
        proxy = True
        app_label = "mobileapi"
        verbose_name = "Locked Reply"
        verbose_name_plural = "Locked Replies"


class MobileSignupUser(User):
    class Meta:
        proxy = True
        app_label = "mobileapi"
        verbose_name = "Mobile Signup User"
        verbose_name_plural = "Mobile Signup List"


@admin.register(MobileGuestTrial)
class MobileGuestTrialAdmin(admin.ModelAdmin):
    list_display = ("guest_id", "ip_address", "credits_used", "trial_used", "last_seen")
    search_fields = ("guest_id", "ip_address")
    list_filter = ("trial_used", "last_seen")
    ordering = ("-last_seen",)


@admin.register(MobileDeviceDailyUsage)
class MobileDeviceDailyUsageAdmin(admin.ModelAdmin):
    list_display = ("device_hash", "day", "used_count", "last_seen")
    search_fields = ("device_hash",)
    list_filter = ("day",)
    ordering = ("-day", "-last_seen")


@admin.register(MobileRecommendedOpener)
class MobileRecommendedOpenerAdmin(admin.ModelAdmin):
    list_display = (
        "text",
        "is_active",
        "sort_order",
        "vault_unblurred_priority",
        "updated_at",
    )
    list_editable = ("is_active", "sort_order", "vault_unblurred_priority")
    list_filter = ("is_active",)
    search_fields = ("text", "why_it_works")
    ordering = ("sort_order", "id")


class DegradationTierInline(admin.TabularInline):
    model = DegradationTier
    extra = 1
    fields = ("tier_type", "sort_order", "threshold", "model", "thinking_level")
    ordering = ("tier_type", "sort_order")


@admin.register(MobileAppConfigProxy)
class MobileAppConfigAdmin(admin.ModelAdmin):
    readonly_fields = ("overlay_default_prompt",)
    fieldsets = (
        ("Free User Limits", {"fields": ("free_daily_credit_limit", "guest_lifetime_credits")}),
        ("Guest Models & Thinking", {"fields": (
            "free_reply_model", "free_reply_thinking",
            "free_opener_model", "free_opener_thinking",
        )}),
        ("Signed-In Non-Subscriber Models & Thinking", {"fields": (
            "registered_reply_model", "registered_reply_thinking",
            "registered_opener_model", "registered_opener_thinking",
        )}),
        ("Overlay Assistant: Models & Prompt", {"fields": (
            "overlay_reply_model", "overlay_reply_thinking", "overlay_fallback_model",
            "overlay_reply_prompt", "overlay_default_prompt",
        ), "description": "Only floating-assistant requests. Overrides apply to all account tiers; credit limits and usage counters still apply. Leave models blank to retain account-tier routing."}),
        ("OCR Thinking", {"fields": (
            "ocr_thinking",
        )}),
        ("Community", {"fields": ("community_default_sort",)}),
        ("Fallback & Legacy", {"fields": ("fallback_model", "subscriber_weekly_limit")}),
        ("Blur Settings", {"fields": ("blur_preview_word_count",)}),
    )
    inlines = [DegradationTierInline]

    @admin.display(description="Built-in overlay writing prompt")
    def overlay_default_prompt(self, obj):
        from conversation.utils.mobile.prompts_mobile import DEFAULT_OVERLAY_REPLY_STYLE
        return DEFAULT_OVERLAY_REPLY_STYLE

    def has_add_permission(self, request):
        return not MobileAppConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MobileLockedReply)
class MobileLockedReplyAdmin(admin.ModelAdmin):
    list_display = ("user", "reply_type", "unlocked", "created_at")
    list_filter = ("reply_type", "unlocked", "created_at")
    search_fields = ("user__username",)
    readonly_fields = ("reply_json", "preview")


@admin.register(MobileGenerationEvent)
class MobileGenerationEventAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "action_type",
        "user_type",
        "user_or_guest",
        "model_used",
        "thinking_used",
        "input_tokens",
        "output_tokens",
        "thinking_tokens",
        "total_tokens",
        "has_reply_ocr_text",
    )
    list_filter = ("action_type", "user_type", "source_type", "created_at")
    date_hierarchy = "created_at"
    search_fields = (
        "user__username",
        "user__email",
        "guest_id_hash",
        "model_used",
        "generated_json",
    )
    readonly_fields = (
        "created_at",
        "user",
        "guest_id_hash",
        "user_type",
        "action_type",
        "source_type",
        "model_used",
        "thinking_used",
        "input_tokens",
        "output_tokens",
        "thinking_tokens",
        "total_tokens",
        "generated_json",
        "reply_ocr_text",
        "metadata",
    )
    ordering = ("-created_at",)

    def user_or_guest(self, obj):
        if obj.user_id:
            return f"{obj.user.username} ({obj.user.email})".strip()
        return obj.guest_id_hash or "guest"

    def has_reply_ocr_text(self, obj):
        return bool((obj.reply_ocr_text or "").strip())

    has_reply_ocr_text.boolean = True


@admin.register(MobileCopyEvent)
class MobileCopyEventAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "copy_type",
        "user_type",
        "user_or_guest",
        "copied_text_preview",
        "has_reply_context",
    )
    list_filter = ("copy_type", "user_type", "created_at")
    date_hierarchy = "created_at"
    search_fields = (
        "user__username",
        "user__email",
        "guest_id_hash",
        "copied_text",
        "reply_context_ocr_text",
    )
    readonly_fields = (
        "created_at",
        "user",
        "guest_id_hash",
        "user_type",
        "copy_type",
        "copied_text",
        "reply_context_ocr_text",
        "generation_event",
    )
    ordering = ("-created_at",)

    def user_or_guest(self, obj):
        if obj.user_id:
            return f"{obj.user.username} ({obj.user.email})".strip()
        return obj.guest_id_hash or "guest"

    def copied_text_preview(self, obj):
        text = (obj.copied_text or "").strip()
        if len(text) <= 80:
            return text
        return f"{text[:80]}..."

    def has_reply_context(self, obj):
        return bool((obj.reply_context_ocr_text or "").strip())

    has_reply_context.boolean = True


@admin.register(MobileInstallAttributionEvent)
class MobileInstallAttributionEventAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "user_or_guest",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "is_organic",
        "ffclid",
        "click_event",
    )
    list_filter = ("is_organic", "utm_source", "utm_medium", "utm_campaign", "created_at")
    date_hierarchy = "created_at"
    search_fields = (
        "user__username",
        "user__email",
        "guest_id_hash",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "ffclid",
        "idempotency_key",
    )
    readonly_fields = (
        "created_at",
        "user",
        "guest_id_hash",
        "install_referrer_raw",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "utm_term",
        "ffclid",
        "click_event",
        "install_begin_at",
        "referrer_click_at",
        "is_organic",
        "app_version",
        "idempotency_key",
        "metadata",
    )
    ordering = ("-created_at",)

    def user_or_guest(self, obj):
        if obj.user_id:
            return f"{obj.user.username} ({obj.user.email})".strip()
        return obj.guest_id_hash or "guest"


class MobileSignupSubscriptionFilter(admin.SimpleListFilter):
    title = "subscription status"
    parameter_name = "subscription_status"

    def lookups(self, request, model_admin):
        return (
            ("subscribed", "Subscribed"),
            ("authenticated_non_subscribed", "Authenticated Non-Subscribed"),
        )

    def queryset(self, request, queryset):
        now = timezone.now()
        value = self.value()
        if value == "subscribed":
            return queryset.filter(
                chat_credit__is_subscribed=True,
            ).filter(
                Q(chat_credit__subscription_expiry__isnull=True)
                | Q(chat_credit__subscription_expiry__gte=now)
            )
        if value == "authenticated_non_subscribed":
            return queryset.exclude(
                Q(chat_credit__is_subscribed=True)
                & (
                    Q(chat_credit__subscription_expiry__isnull=True)
                    | Q(chat_credit__subscription_expiry__gte=now)
                )
            )
        return queryset


@admin.register(MobileSignupUser)
class MobileSignupUserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "subscription_status", "mobile_access", "last_active", "date_joined")
    list_filter = (MobileSignupSubscriptionFilter, "date_joined")
    search_fields = ("username", "email")
    ordering = ("-date_joined",)

    def get_queryset(self, request):
        generation_exists = MobileGenerationEvent.objects.filter(user=OuterRef("pk"))
        copy_exists = MobileCopyEvent.objects.filter(user=OuterRef("pk"))

        return (
            super()
            .get_queryset(request)
            .select_related("chat_credit")
            .annotate(
                has_mobile_generation=Exists(generation_exists),
                has_mobile_copy=Exists(copy_exists),
                last_generation_at=Max("mobile_generation_events__created_at"),
                last_copy_at=Max("mobile_copy_events__created_at"),
            )
            .filter(Q(has_mobile_generation=True) | Q(has_mobile_copy=True))
        )

    def subscription_status(self, obj):
        chat_credit = getattr(obj, "chat_credit", None)
        if not isinstance(chat_credit, ChatCredit):
            return "authenticated_non_subscribed"

        if not chat_credit.is_subscribed:
            return "authenticated_non_subscribed"

        expiry = chat_credit.subscription_expiry
        if expiry and expiry < timezone.now():
            return "authenticated_non_subscribed"

        return "subscribed"

    def last_active(self, obj):
        generation_at = getattr(obj, "last_generation_at", None)
        copy_at = getattr(obj, "last_copy_at", None)

        if generation_at and copy_at:
            return generation_at if generation_at >= copy_at else copy_at
        return generation_at or copy_at

    @admin.display(description="Complimentary mobile access")
    def mobile_access(self, obj):
        credit = getattr(obj, "chat_credit", None)
        if not isinstance(credit, ChatCredit):
            return "No account credits"
        return format_html('<a href="{}">{}</a>',
            reverse("admin:conversation_chatcredit_change", args=[credit.pk]),
            "Active - manage" if credit.has_mobile_full_access else "Grant access")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
