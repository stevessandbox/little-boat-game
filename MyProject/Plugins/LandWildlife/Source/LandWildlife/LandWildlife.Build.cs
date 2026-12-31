using UnrealBuildTool;

public class LandWildlife : ModuleRules
{
	public LandWildlife(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new[] { "Water", "RenderCore", "RHI" });
	}
}
