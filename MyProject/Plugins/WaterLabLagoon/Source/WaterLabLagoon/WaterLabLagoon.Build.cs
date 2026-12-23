using UnrealBuildTool;

public class WaterLabLagoon : ModuleRules
{
    public WaterLabLagoon(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "WaterLabWaves" });
        PrivateDependencyModuleNames.AddRange(new[] { "RenderCore", "RHI" });
    }
}
