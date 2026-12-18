using UnrealBuildTool;

public class SpaceGameTarget : TargetRules
{
    public SpaceGameTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V7;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
        ExtraModuleNames.Add("PlanetCore");
        ExtraModuleNames.Add("SpaceGame");
    }
}
