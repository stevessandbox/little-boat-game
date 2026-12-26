using UnrealBuildTool;

public class StylisedWaterLab : ModuleRules
{
	public StylisedWaterLab(ReadOnlyTargetRules target) : base(target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
	}
}
