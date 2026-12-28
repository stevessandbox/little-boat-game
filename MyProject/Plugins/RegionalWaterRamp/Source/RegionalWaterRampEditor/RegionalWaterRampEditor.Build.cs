using UnrealBuildTool;

public class RegionalWaterRampEditor : ModuleRules
{
    public RegionalWaterRampEditor(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[]
        {
            "Core", "CoreUObject", "Engine", "UnrealEd", "MaterialEditor", "Water", "RegionalWaterRamp"
        });
    }
}
