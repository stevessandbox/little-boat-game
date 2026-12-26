using UnrealBuildTool;

public class WaterLabLagoon : ModuleRules
{
    public WaterLabLagoon(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        // File-scope using-directives collide when this module is rebuilt as unity.
        bUseUnity = false;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "WaterLabWaves" });
        PrivateDependencyModuleNames.AddRange(new[] { "RenderCore", "RHI" });
    }
}
