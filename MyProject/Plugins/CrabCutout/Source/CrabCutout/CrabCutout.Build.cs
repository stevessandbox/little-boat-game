using UnrealBuildTool;

public class CrabCutout : ModuleRules
{
	public CrabCutout(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "LandWildlife" });
	}
}
