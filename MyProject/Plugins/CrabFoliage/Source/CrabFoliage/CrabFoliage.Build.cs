using UnrealBuildTool;

public class CrabFoliage : ModuleRules
{
	public CrabFoliage(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "LandWildlife" });
	}
}
