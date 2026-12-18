using UnrealBuildTool;

public class SpaceGame : ModuleRules
{
    public SpaceGame(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        CppCompileWarningSettings.ShadowVariableWarningLevel = WarningLevel.Warning;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "AssetRegistry", "ProceduralMeshComponent", "PlanetCore", "RenderCore", "RHI", "Slate", "SlateCore", "Json" });
        PrivateDependencyModuleNames.AddRange(new[] { "PhysicsCore", "Chaos", "HairStrandsCore", "ChaosClothAssetEngine", "ImageCore", "ImageWrapper" });
        // Phase B MetaHuman + GASP runtime animation modules
        PrivateDependencyModuleNames.AddRange(new[]
        {
            "PoseSearch",
            "MotionTrajectory",
            "MotionWarping",
            "Chooser",
            "IKRig",
            "ControlRig",
            "RigLogicModule",
            "MetaHumanCoreTech",
            "ContextualAnimation",
            "SmartObjectsModule",
            "StateTreeModule",
            "GameplayStateTreeModule",
            "GameplayTags"
        });
        if (Target.bBuildEditor)
        {
            PrivateDependencyModuleNames.AddRange(new[]
            {
                "MetaHumanCharacter",
                "MetaHumanCharacterEditor",
                "MetaHumanCharacterPalette",
                "MetaHumanDefaultPipeline"
            });
        }
    }
}
