"""Exact UTF-8/LF replacements for this installed UE 5.8 shader revision.

Paths are relative to Engine/Shaders/Private. This module performs no file I/O.
Every pair requires exactly one occurrence in the corresponding preimage.
"""
GATHER = "Lumen/LumenScreenProbeGather.usf"
TRACE = "Lumen/LumenScreenProbeTracing.usf"
REFLECT = "Lumen/LumenReflectionTracing.usf"
VELOCITY = "Nanite/NaniteVertexDeformation.ush"
_GATHER_SHA = "b55662868521b5f818640d287a84e7daff67c2a87f7336e0bbae4efc65faf61e"
_TRACE_SHA = "f761d81add7f8fdaabdf3e3487cf22c89eebf6764ac8f02d2229b65a1a32b4e4"
_REFLECT_SHA = "09e4c2c6a6b1be41abbe9d1840f462b08efe7623589853918dad65c192b93015"
_VELOCITY_SHA = "3a84d28118722010935fff299b366727d7c6ba698f215bdbc337ef0f522d293d"


def _planes() -> list[tuple[str, str]]:
    # Both sides of each plane comparison must always use the same coordinate frame.
    corners = "\n".join(
        "\t\tfloat3 Position" + coord +
        " = GetWorldPositionFromScreenUV(GetScreenUVFromScreenTileCoord(ScreenTileCoord00" +
        offset + "), CornerDepths." + channel + ");"
        for coord, offset, channel in (
            ("00", "", "x"), ("10", " + uint2(1, 0)", "y"),
            ("01", " + uint2(0, 1)", "z"), ("11", " + uint2(1, 1)", "w")
        )
    )
    # These helpers' position arguments now always refer to translated world points.
    places = [
        corners,
        "float3 ProbePosition = GetWorldPositionFromScreenUV(GetScreenUVFromScreenProbePosition(AdaptiveProbeScreenPosition), AdaptiveProbeDepth);",
        "float3 JitteredPosition = GetWorldPositionFromScreenUV(JitteredScreenUV, JitteredSceneDepth);",
        "float3 WorldPosition = GetWorldPositionFromScreenUV(ScreenUV, ScreenProbeMaterial.SceneDepth);\n\t\t\tfloat2 NoiseOffset = 0.0f;",
        "float3 WorldPosition = GetWorldPositionFromScreenUV(ScreenUV, ScreenProbeMaterial.SceneDepth);\n\t\t\tfloat4 ScenePlane = float4(ScreenProbeMaterial.WorldNormal, dot(WorldPosition, ScreenProbeMaterial.WorldNormal));",
    ]
    old = "GetWorldPositionFromScreenUV("
    new = "GetTranslatedWorldPositionFromScreenUV("
    edits = [(s, s.replace(old, new)) for s in places]
    edits.append((
        "const float3 WorldPosition = TranslatedWorldPosition - DFHackToFloat(PrimaryView.PreViewTranslation);",
        "const float3 WorldPosition = TranslatedWorldPosition; // Shared translated frame for the surface and probe planes."
    ))
    return edits


def world_position_edits() -> dict[str, tuple[str, list[tuple[str, str]]]]:
    """Four separately selectable experiments. No platform, quality or gameplay changes."""
    distance = (
        "GetDistanceToCameraFromViewVector(DFHackToFloat(PrimaryView.WorldCameraOrigin) - WorldPosition)",
        "GetDistanceToCameraFromViewVector(PrimaryView.TranslatedWorldCameraOrigin - TranslatedWorldPosition)"
    )
    return {
        GATHER: (_GATHER_SHA, _planes()),
        TRACE: (_TRACE_SHA, [
            distance,
            ("length(WorldPosition - SamplePosition)", "length(TranslatedWorldPosition - TranslatedSamplePosition)"),
        ]),
        REFLECT: (_REFLECT_SHA, [distance]),
        VELOCITY: (_VELOCITY_SHA, [(
            "// Applying the WorldToLocal matrix requires world space inputs.\n"
            "\tconst FDFVector3 WorldPos = DFFastSubtract(TranslatedWorldPos, NaniteView.PreViewTranslation);\n"
            "\tconst float3 PostDeformPos = DFMultiplyAffineDemote(WorldPos, InstanceData.WorldToLocal);",
            "// Keep the unprojected point in the same translated frame as rasterization.\n"
            "\tconst float4x4 TranslatedWorldToLocal = DFFastToTranslatedWorld(InstanceData.WorldToLocal, NaniteView.PreViewTranslation);\n"
            "\tconst float3 PostDeformPos = mul(float4(TranslatedWorldPos, 1.0f), TranslatedWorldToLocal).xyz;"
        )]),
    }


def optional_fog_origin_edits() -> dict[str, tuple[str, list[tuple[str, str]]]]:
    """Independent of trace distance. Append the pair to TRACE before validating the common preimage."""
    return {TRACE: (_TRACE_SHA, [(
        "GetFogOnLuminance(Lighting.rgb, SamplePosition, RayWorldDirection, OpaqueHitDistance, bHit)",
        "GetFogOnLuminance(Lighting.rgb, TranslatedSamplePosition - PrimaryView.TranslatedWorldCameraOrigin, RayWorldDirection, OpaqueHitDistance, bHit)"
    )])}

BRDF = "Lumen/LumenScreenProbeGatherScreenData.usf"
FILTER = "Lumen/LumenScreenProbeFiltering.usf"


def companion_gather_edits() -> dict[str, tuple[str, list[tuple[str, str]]]]:
    """Separately opt into gather BRDF weights and the spatial/temporal probe filter."""
    def translated(source: str) -> tuple[str, str]:
        return source, source.replace("GetWorldPositionFromScreenUV(", "GetTranslatedWorldPositionFromScreenUV(")

    pixel = "float3 PixelPosition = GetWorldPositionFromScreenUV(PixelScreenUV, Material.SceneDepth);"
    plane = "float4 PixelPlane = float4(Material.WorldNormal, dot(Material.WorldNormal, PixelPosition));"
    probe = "float3 ProbeWorldPosition = GetWorldPositionFromScreenUV(ScreenUV, ProbeSceneDepth);"
    centre = "float3 WorldPosition = GetWorldPositionFromScreenUV(ScreenUV, SceneDepth);"
    return {
        BRDF: ("6ab29ea72a7263c402b9ff05eb56f07bf6338c194efac288e11eb1490268558d", [
            translated(pixel + "\n\t\t\t" + plane + "\n\t\t\t" + probe),
            translated(pixel + "\n\t\t\t\t" + plane),
            translated("GroupMemoryBarrierWithGroupSync();\n\n\t\t\t" + probe),
        ]),
        FILTER: ("59e5aefcc07689a299d36f0c0ab5f170731968d816a94005937f66ecba84a55b", [
            translated(centre + "\n\t\t\tfloat3 SceneNormal = GetScreenProbeNormal(ScreenProbeAtlasCoord);"),
            (
                "HistoryScreenProbeTranslatedWorldPosition[NeighborHistoryScreenProbeCoord] - DFHackToFloat(PrimaryView.PrevPreViewTranslation)",
                "HistoryScreenProbeTranslatedWorldPosition[NeighborHistoryScreenProbeCoord] + DFFastLocalSubtractDemote(PrimaryView.PreViewTranslation, PrimaryView.PrevPreViewTranslation)"
            ),
            translated("float3 NeighborWorldPosition = GetWorldPositionFromScreenUV(NeighborScreenUV, NeighborSceneDepth);"),
            translated(centre + "\n\n\t\t\tfloat2 ProbeTexelCenter = GetProbeTexelCenter(ScreenTileCoord);"),
        ]),
    }

