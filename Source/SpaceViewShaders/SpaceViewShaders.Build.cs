using UnrealBuildTool;

public class SpaceViewShaders : ModuleRules
{
    public SpaceViewShaders(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "Core", "RenderCore" });
    }
}
