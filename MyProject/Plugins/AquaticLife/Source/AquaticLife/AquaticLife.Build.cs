using UnrealBuildTool;

public class AquaticLife : ModuleRules
{
	public AquaticLife(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new[] { "Water", "RenderCore", "RHI", "ImageCore" });
	}
}
