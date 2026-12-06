from decimal import Decimal

from django.contrib import admin
from django.db.models import Count, F, Q, Sum

from .models import GameRound

AGG = dict(
    rounds=Count("id"),
    player_wins=Count("id", filter=Q(payout__gt=F("stake"))),
    casino_wins=Count("id", filter=Q(payout__lt=F("stake"))),
    pushes=Count("id", filter=Q(payout=F("stake"))),
    staked=Sum("stake"),
    paid=Sum("payout"),
)


def _row(label, data):
    staked = data["staked"] or Decimal("0")
    paid = data["paid"] or Decimal("0")
    rtp = (paid / staked * 100) if staked else None
    return {
        "label": label,
        "rounds": data["rounds"],
        "player_wins": data["player_wins"],
        "casino_wins": data["casino_wins"],
        "pushes": data["pushes"],
        "staked": staked,
        "paid": paid,
        "profit": staked - paid,
        "rtp": rtp,
        "edge": (100 - rtp) if rtp is not None else None,
    }


@admin.register(GameRound)
class GameRoundAdmin(admin.ModelAdmin):
    change_list_template = "casino/admin/casino/gameround/change_list.html"
    list_display = ("created_at", "game", "user", "stake", "payout", "casino_result")
    list_filter = ("game", "via_dashboard", "created_at")
    date_hierarchy = "created_at"
    search_fields = ("user__username",)

    @admin.display(description="Casino result")
    def casino_result(self, obj):
        return obj.stake - obj.payout

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        try:
            qs = response.context_data["cl"].queryset
        except (AttributeError, KeyError):
            return response

        by_game = {r["game"]: r for r in qs.order_by().values("game").annotate(**AGG)}
        rows = [_row(label, by_game[key])
                for key, label in GameRound.GAME_CHOICES if key in by_game]
        dash = qs.filter(via_dashboard=True).aggregate(**AGG)
        if dash["rounds"]:
            rows.append(_row("Multi-slot dashboard (already included in the slots above)", dash))

        response.context_data["game_stats"] = rows
        response.context_data["game_stats_total"] = _row("All games", qs.aggregate(**AGG))
        return response