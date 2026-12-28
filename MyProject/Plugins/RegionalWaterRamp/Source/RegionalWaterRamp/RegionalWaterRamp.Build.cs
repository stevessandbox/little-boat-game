using UnrealBuildTool;

public class RegionalWaterRamp : ModuleRules
{
    public RegionalWaterRamp(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "Water" });
    }
}
