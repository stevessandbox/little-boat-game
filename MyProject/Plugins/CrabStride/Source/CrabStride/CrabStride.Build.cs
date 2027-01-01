using UnrealBuildTool;

public class CrabStride : ModuleRules
{
	public CrabStride(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "LandWildlife" });
	}
}
