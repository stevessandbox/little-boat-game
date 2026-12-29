#include "TernDryInterior.h"

#include "DryInteriorStencilSetup.h"
#include "Engine/World.h"

void FTernDryInteriorModule::StartupModule()
{
	WorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddRaw(this, &FTernDryInteriorModule::HandleWorldCleanup);
}

void FTernDryInteriorModule::ShutdownModule()
{
	if (WorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(WorldCleanupHandle);
		WorldCleanupHandle.Reset();
	}
	ADryInteriorStencilSetup::RestoreIfUnused();
}

void FTernDryInteriorModule::HandleWorldCleanup(UWorld* World, bool bSessionEnded, bool bCleanupResources)
{
	ADryInteriorStencilSetup::RestoreIfUnused(World);
}

IMPLEMENT_MODULE(FTernDryInteriorModule, TernDryInterior);
