using System.IO;
using EpicGames.Core;
using UnrealBuildTool;

public class SpaceGame : ModuleRules
{
    public SpaceGame(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        CppCompileWarningSettings.ShadowVariableWarningLevel = WarningLevel.Off;
        CheckCloudPatch();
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
    // The clouds send the engine numbers that only our patched shaders understand (Docs/SETUP.md, step 3). A plain engine is fine, the clouds are
    // plainer then. An engine with another version of the patch than this code was written for is not: stop, and say what to do.
    const int CloudPatch = 5;
    const int OldestCloudPatch = 3; // with 3 and 4 the game leaves out what only a later number understands (FollowDrift, bWholeCapture in SpaceCloudscape.cpp)

    private void CheckCloudPatch()
    {
        string Shader = Path.Combine(EngineDirectory, "Shaders", "Private", "VolumetricCloud.usf");
        string Sign = Path.Combine(EngineDirectory, "Shaders", "Shared", "SpaceGameClouds.h");
        ExternalDependencies.Add(Shader); // look again when it changes
        if (!File.Exists(Shader) || !File.ReadAllText(Shader).Contains("patch_cloud_steps.py")) { return; }
        int Found = 1; // the first versions left no number
        if (File.Exists(Sign))
        {
            ExternalDependencies.Add(Sign);
            // By its name, not by its place: the file may say more than the number.
            var Number = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(Sign), @"#define\s+SPACE_GAME_CLOUDS\s+(\d+)");
            if (Number.Success) { Found = int.Parse(Number.Groups[1].Value); }
        }
        if (Found >= OldestCloudPatch && Found <= CloudPatch) { return; }
        throw new BuildException("The cloud patch in this engine has number {0}, the game needs {2} to {1}. " + (Found < OldestCloudPatch
            ? "Fetch the assets again and run: python Tools/engine/patch_cloud_steps.py \"<folder of UE 5.8>\" --again (Docs/SETUP.md, step 3), then build."
            : "The patch is newer than this code: git pull, then build."), Found, CloudPatch, OldestCloudPatch);
    }
}
