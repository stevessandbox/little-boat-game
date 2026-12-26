using UnrealBuildTool;

public class WaterLabHybrid : ModuleRules
{
    public WaterLabHybrid(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[]
        {
            "Core", "CoreUObject", "Engine", "Water", "WaterLabLagoon", "WaterLabWaves"
        });
    }
}
