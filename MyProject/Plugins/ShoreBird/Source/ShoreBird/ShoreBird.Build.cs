using UnrealBuildTool;

public class ShoreBird : ModuleRules
{
	public ShoreBird(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new[] { "Water", "RenderCore", "RHI" });
	}
}
