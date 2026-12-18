using UnrealBuildTool;

public class SpaceGameEditorTarget : TargetRules
{
    public SpaceGameEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V7;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
        ExtraModuleNames.Add("PlanetCore");
        ExtraModuleNames.Add("SpaceGame");
        ExtraModuleNames.Add("SpaceViewShaders");
    }
}
