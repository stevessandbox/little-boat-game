#include "DryInteriorStencilSetup.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

namespace
{
	constexpr int32 StencilCustomDepthMode = 3;

	bool GApplied = false;
	int32 GPreviousCustomDepth = INDEX_NONE;

	IConsoleVariable* CustomDepthCVar()
	{
		return IConsoleManager::Get().FindConsoleVariable(TEXT("r.CustomDepth"));
	}

	bool WorldHasSetupActor(const UWorld* World, const AActor* IgnoreActor)
	{
		if (!World || World->bIsTearingDown)
		{
			return false;
		}

		for (TActorIterator<ADryInteriorStencilSetup> It(const_cast<UWorld*>(World)); It; ++It)
		{
			const ADryInteriorStencilSetup* Actor = *It;
			if (Actor && Actor != IgnoreActor && !Actor->IsActorBeingDestroyed())
			{
				return true;
			}
		}
		return false;
	}

	bool AnyLoadedWorldNeedsStencil(const UWorld* IgnoreWorld, const AActor* IgnoreActor)
	{
		if (!GEngine)
		{
			return false;
		}

		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			const UWorld* World = Context.World();
			if (!World || World == IgnoreWorld)
			{
				continue;
			}
			if (WorldHasSetupActor(World, IgnoreActor))
			{
				return true;
			}
		}
		return false;
	}
}

ADryInteriorStencilSetup::ADryInteriorStencilSetup()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	bAllowTickBeforeBeginPlay = true;
	SetActorHiddenInGame(true);
	SetCanBeDamaged(false);
}

bool ADryInteriorStencilSetup::IsRuntimeInstance() const
{
	return !HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject) && !IsTemplate();
}

void ADryInteriorStencilSetup::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (IsRuntimeInstance())
	{
		ApplyStencilMode();
	}
}

void ADryInteriorStencilSetup::BeginPlay()
{
	Super::BeginPlay();
	if (IsRuntimeInstance())
	{
		ApplyStencilMode();
	}
}

void ADryInteriorStencilSetup::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (IsRuntimeInstance())
	{
		RestoreIfUnused(nullptr, this);
	}
	Super::EndPlay(EndPlayReason);
}

void ADryInteriorStencilSetup::Destroyed()
{
	if (IsRuntimeInstance())
	{
		RestoreIfUnused(nullptr, this);
	}
	Super::Destroyed();
}

void ADryInteriorStencilSetup::BeginDestroy()
{
	if (IsRuntimeInstance())
	{
		RestoreIfUnused(GetWorld(), this);
	}
	Super::BeginDestroy();
}

void ADryInteriorStencilSetup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsRuntimeInstance())
	{
		ApplyStencilMode();
	}
}

bool ADryInteriorStencilSetup::ShouldTickIfViewportsOnly() const
{
	return true;
}

void ADryInteriorStencilSetup::ApplyStencilMode()
{
	IConsoleVariable* Var = CustomDepthCVar();
	if (!Var)
	{
		return;
	}

	if (!GApplied)
	{
		GPreviousCustomDepth = Var->GetInt();
		GApplied = true;
	}

	if (Var->GetInt() != StencilCustomDepthMode)
	{
		Var->Set(StencilCustomDepthMode, ECVF_SetByConsole);
	}
}

void ADryInteriorStencilSetup::RestoreIfUnused(const UWorld* IgnoreWorld, const AActor* IgnoreActor)
{
	if (!GApplied)
	{
		return;
	}

	if (AnyLoadedWorldNeedsStencil(IgnoreWorld, IgnoreActor))
	{
		return;
	}

	IConsoleVariable* Var = CustomDepthCVar();
	if (Var && GPreviousCustomDepth != INDEX_NONE && Var->GetInt() == StencilCustomDepthMode)
	{
		Var->Set(GPreviousCustomDepth, ECVF_SetByConsole);
	}

	GApplied = false;
	GPreviousCustomDepth = INDEX_NONE;
}
