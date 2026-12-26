using UnrealBuildTool;

// Engine-independent planet maths (terrain, level of detail, meshing, scatter).
// The sources under Private/Core use no Unreal types and also build standalone; see the Makefile.
public class PlanetCore : ModuleRules
{
    public PlanetCore(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false; // every file has helpers of its own under the same names; merged into one they clash
        PublicDependencyModuleNames.AddRange(new[] { "Core" });
    }
}
