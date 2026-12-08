from rest_framework import serializers

from .models import Faction, GameSystem, Manufacturer, Miniature, MiniatureRequest, Paint, Technique, Tool


class GameSystemSerializer(serializers.ModelSerializer):
    class Meta:
        model = GameSystem
        fields = ["id", "name"]


class FactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Faction
        fields = ["id", "name", "game_system"]


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = ["id", "name"]


class MiniatureSerializer(serializers.ModelSerializer):
    game_system = GameSystemSerializer(read_only=True)
    faction = FactionSerializer(read_only=True)
    manufacturer = ManufacturerSerializer(read_only=True)

    class Meta:
        model = Miniature
        fields = ["id", "name", "game_system", "faction", "manufacturer", "image"]


class MiniatureShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Miniature
        fields = ["id", "name", "image"]


class MiniatureRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = MiniatureRequest
        fields = ["id", "name", "game_system", "faction", "note", "status", "miniature", "admin_note", "created_at"]
        read_only_fields = ["status", "miniature", "admin_note", "created_at"]


class PaintSerializer(serializers.ModelSerializer):
    brand = serializers.CharField(source="range.brand.name", read_only=True)
    range = serializers.CharField(source="range.name", read_only=True)

    class Meta:
        model = Paint
        fields = ["id", "brand", "range", "name", "type", "hex_color"]


class TechniqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Technique
        fields = ["id", "name", "description"]


class ToolSerializer(serializers.ModelSerializer):
    is_custom = serializers.BooleanField(read_only=True)

    class Meta:
        model = Tool
        fields = ["id", "name", "category", "brand", "is_custom"]
