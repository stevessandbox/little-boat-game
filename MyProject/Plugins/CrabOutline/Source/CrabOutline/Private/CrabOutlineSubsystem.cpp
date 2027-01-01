#include "CrabOutlineSubsystem.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr int32 StencilCustomDepthMode = 3;
	constexpr int32 CrabStencilValue = 47;
	const TCHAR* OutlineMaterialPath = TEXT("/Game/IslandStyle/CrabOutline/M_CrabOutline.M_CrabOutline");

	TAutoConsoleVariable<int32> CVarOutlineMode(
		TEXT("crab.Outline.Mode"),
		0,
		TEXT("Crab outline experiment: 0 off, 1 visible dark outlines, 2 visible dark and occluded white outlines."),
		ECVF_Default);

	TAutoConsoleVariable<float> CVarOutlineThickness(
		TEXT("crab.Outline.Thickness"),
		1.5f,
		TEXT("Outline radius in pixels at the current view size. Default 1.5."),
		ECVF_Default);

	TAutoConsoleVariable<float> CVarOutlineDepthBias(
		TEXT("crab.Outline.DepthBias"),
		8.0f,
		TEXT("Visible-crab depth bias in centimetres. Custom Depth within this of Scene Depth counts as visible."),
		ECVF_Default);

	TAutoConsoleVariable<int32> CVarOutlineDebug(
		TEXT("crab.Outline.Debug"),
		0,
		TEXT("0 off, 1 tint crab stencil, 2 tint visible crabs green and occluded crabs magenta."),
		ECVF_Default);

	TAutoConsoleVariable<int32> CVarOutlineStabilize(
		TEXT("crab.Outline.StabilizeCustomDepth"),
		1,
		TEXT("1 keeps Custom Depth unjittered while outlines are active so thin edges stay aligned with TSR-resolved scene colour."),
		ECVF_Default);

	IConsoleVariable* CustomDepthCVar()
	{
		return IConsoleManager::Get().FindConsoleVariable(TEXT("r.CustomDepth"));
	}

	IConsoleVariable* CustomDepthJitterCVar()
	{
		return IConsoleManager::Get().FindConsoleVariable(TEXT("r.CustomDepthTemporalAAJitter"));
	}
}

bool UCrabOutlineSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UCrabOutlineSubsystem::Deinitialize()
{
	Restore();
	Super::Deinitialize();
}

TStatId UCrabOutlineSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UCrabOutlineSubsystem, STATGROUP_Tickables);
}

void UCrabOutlineSubsystem::Tick(float DeltaTime)
{
	Apply();
}

void UCrabOutlineSubsystem::Apply()
{
	const int32 Mode = FMath::Clamp(CVarOutlineMode.GetValueOnGameThread(), 0, 2);
	if (Mode <= 0)
	{
		if (AppliedMode != 0 || bCustomDepthApplied || Volume)
		{
			Restore();
		}
		return;
	}

	ApplyCustomDepthMode();
	if (CVarOutlineStabilize.GetValueOnGameThread() != 0)
	{
		ApplyCustomDepthJitter();
	}
	else
	{
		RestoreCustomDepthJitter();
	}
	TagCrabMeshes(true);
	EnsureVolume();

	if (OutlineMid)
	{
		OutlineMid->SetScalarParameterValue(TEXT("Mode"), float(Mode));
		OutlineMid->SetScalarParameterValue(TEXT("ThicknessPx"), CVarOutlineThickness.GetValueOnGameThread());
		OutlineMid->SetScalarParameterValue(TEXT("DepthBiasCm"), CVarOutlineDepthBias.GetValueOnGameThread());
		OutlineMid->SetScalarParameterValue(TEXT("StencilId"), float(CrabStencilValue));
		OutlineMid->SetScalarParameterValue(TEXT("Debug"), float(CVarOutlineDebug.GetValueOnGameThread()));
	}

	AppliedMode = Mode;
}

void UCrabOutlineSubsystem::Restore()
{
	TagCrabMeshes(false);
	DestroyVolume();
	RestoreCustomDepthJitter();
	RestoreCustomDepthMode();
	AppliedMode = 0;
}

void UCrabOutlineSubsystem::ApplyCustomDepthMode()
{
	IConsoleVariable* Var = CustomDepthCVar();
	if (!Var)
	{
		return;
	}

	if (!bCustomDepthApplied)
	{
		PreviousCustomDepth = Var->GetInt();
		bCustomDepthApplied = true;
	}

	if (Var->GetInt() != StencilCustomDepthMode)
	{
		Var->Set(StencilCustomDepthMode, ECVF_SetByConsole);
	}
}

void UCrabOutlineSubsystem::RestoreCustomDepthMode()
{
	if (!bCustomDepthApplied)
	{
		return;
	}

	IConsoleVariable* Var = CustomDepthCVar();
	if (Var && PreviousCustomDepth != INDEX_NONE && Var->GetInt() == StencilCustomDepthMode)
	{
		Var->Set(PreviousCustomDepth, ECVF_SetByConsole);
	}

	bCustomDepthApplied = false;
	PreviousCustomDepth = INDEX_NONE;
}

void UCrabOutlineSubsystem::ApplyCustomDepthJitter()
{
	IConsoleVariable* Var = CustomDepthJitterCVar();
	if (!Var)
	{
		return;
	}

	if (!bCustomDepthJitterApplied)
	{
		PreviousCustomDepthJitter = Var->GetInt();
		bCustomDepthJitterApplied = true;
	}

	// After TSR the scene colour is unjittered. Keep Custom Depth on the same
	// unjittered grid so thin outlines do not crawl with the temporal sample.
	if (Var->GetInt() != 0)
	{
		Var->Set(0, ECVF_SetByConsole);
	}
}

void UCrabOutlineSubsystem::RestoreCustomDepthJitter()
{
	if (!bCustomDepthJitterApplied)
	{
		return;
	}

	IConsoleVariable* Var = CustomDepthJitterCVar();
	if (Var && PreviousCustomDepthJitter != INDEX_NONE && Var->GetInt() == 0)
	{
		Var->Set(PreviousCustomDepthJitter, ECVF_SetByConsole);
	}

	bCustomDepthJitterApplied = false;
	PreviousCustomDepthJitter = INDEX_NONE;
}

bool UCrabOutlineSubsystem::IsCrabMesh(const UInstancedStaticMeshComponent* Component) const
{
	if (!Component)
	{
		return false;
	}

	const UStaticMesh* Mesh = Component->GetStaticMesh();
	if (!Mesh)
	{
		return false;
	}

	const FString Name = Mesh->GetName();
	if (Name.Contains(TEXT("Print"), ESearchCase::IgnoreCase))
	{
		return false;
	}
	return Name.Contains(TEXT("Crab"), ESearchCase::IgnoreCase);
}

void UCrabOutlineSubsystem::TagCrabMeshes(bool bEnable)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	for (TActorIterator<AActor> It(World); It; ++It)
	{
		TArray<UInstancedStaticMeshComponent*> Components;
		It->GetComponents<UInstancedStaticMeshComponent>(Components);
		for (UInstancedStaticMeshComponent* Component : Components)
		{
			if (!IsCrabMesh(Component))
			{
				continue;
			}

			const bool bWanted = bEnable;
			if (Component->bRenderCustomDepth != bWanted
				|| (bWanted && Component->CustomDepthStencilValue != CrabStencilValue))
			{
				Component->SetRenderCustomDepth(bWanted);
				Component->SetCustomDepthStencilValue(bWanted ? CrabStencilValue : 0);
				Component->SetCustomDepthStencilWriteMask(ERendererStencilMask::ERSM_Default);
			}
		}
	}
}

void UCrabOutlineSubsystem::EnsureVolume()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	if (!OutlineMaterial)
	{
		OutlineMaterial = LoadObject<UMaterialInterface>(nullptr, OutlineMaterialPath);
		if (!OutlineMaterial)
		{
			if (!bLoggedMissingMaterial)
			{
				UE_LOG(LogTemp, Warning, TEXT("CrabOutline: missing %s"), OutlineMaterialPath);
				bLoggedMissingMaterial = true;
			}
			return;
		}
	}

	if (!OutlineMid)
	{
		OutlineMid = UMaterialInstanceDynamic::Create(OutlineMaterial, this);
	}

	if (!Volume)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Spawn.ObjectFlags |= RF_Transient;
		Volume = World->SpawnActor<APostProcessVolume>(Spawn);
		if (!Volume)
		{
			return;
		}
		Volume->bUnbound = true;
		Volume->bEnabled = true;
		Volume->BlendWeight = 1.f;
		Volume->Priority = 100.f;
	}

	Volume->Settings.AddBlendable(OutlineMid, 1.f);
}

void UCrabOutlineSubsystem::DestroyVolume()
{
	if (Volume)
	{
		Volume->Destroy();
		Volume = nullptr;
	}
	OutlineMid = nullptr;
}
