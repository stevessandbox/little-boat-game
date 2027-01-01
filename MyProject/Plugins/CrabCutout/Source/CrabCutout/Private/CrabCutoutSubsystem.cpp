#include "CrabCutoutSubsystem.h"

#include "CrabCutoutRig.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "CollisionQueryParams.h"
#include "LandWildlifeManager.h"
#include "Materials/MaterialInterface.h"

namespace
{
	const TCHAR* PlanePath = TEXT("/Engine/BasicShapes/Plane.Plane");
	const TCHAR* ShadowPath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_Shadow.MI_Shadow");
	const TCHAR* IdlePath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_Idle.MI_Idle");
	const TCHAR* ScuttleAPath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_ScuttleA.MI_ScuttleA");
	const TCHAR* ScuttleBPath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_ScuttleB.MI_ScuttleB");
	const TCHAR* AlertPath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_Alert.MI_Alert");
	const TCHAR* ThreatPath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_Threat.MI_Threat");
	const TCHAR* RetreatPath = TEXT("/Game/IslandStyle/Prototype16/Materials/MI_Retreat.MI_Retreat");
}

bool UCrabCutoutSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UCrabCutoutSubsystem::Deinitialize()
{
	ClearRigs();
	HideSourceCrabs(false);
	Super::Deinitialize();
}

TStatId UCrabCutoutSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UCrabCutoutSubsystem, STATGROUP_Tickables);
}

bool UCrabCutoutSubsystem::IsPrototypeMap() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	const FString Map = World->GetOutermost() ? World->GetOutermost()->GetName() : World->GetMapName();
	return Map.Contains(TEXT("Prototype16"));
}

void UCrabCutoutSubsystem::Tick(float DeltaTime)
{
	if (!IsPrototypeMap())
	{
		return;
	}
	if (!EnsureAssets())
	{
		return;
	}
	HideSourceCrabs(true);
	SyncRigs();
}

bool UCrabCutoutSubsystem::EnsureAssets()
{
	if (bAssetsReady)
	{
		return true;
	}

	Plane = LoadObject<UStaticMesh>(nullptr, PlanePath);
	ShadowMat = LoadObject<UMaterialInterface>(nullptr, ShadowPath);
	IdleMat = LoadObject<UMaterialInterface>(nullptr, IdlePath);
	ScuttleAMat = LoadObject<UMaterialInterface>(nullptr, ScuttleAPath);
	ScuttleBMat = LoadObject<UMaterialInterface>(nullptr, ScuttleBPath);
	AlertMat = LoadObject<UMaterialInterface>(nullptr, AlertPath);
	ThreatMat = LoadObject<UMaterialInterface>(nullptr, ThreatPath);
	RetreatMat = LoadObject<UMaterialInterface>(nullptr, RetreatPath);

	bAssetsReady = Plane && ShadowMat && IdleMat && ScuttleAMat && ScuttleBMat && AlertMat && ThreatMat && RetreatMat;
	if (!bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Warning, TEXT("CrabCutout: Prototype 16 pose materials or plane mesh are missing."));
		bLoggedMissing = true;
	}
	else if (bAssetsReady && !bLoggedMissing)
	{
		UE_LOG(LogTemp, Log, TEXT("CrabCutout: Prototype 16 pose sprites are ready."));
		bLoggedMissing = true;
	}
	return bAssetsReady;
}

bool UCrabCutoutSubsystem::IsCrabBody(const UInstancedStaticMeshComponent* Component) const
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

void UCrabCutoutSubsystem::HideSourceCrabs(bool bHide)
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
			if (!IsCrabBody(Component))
			{
				continue;
			}
			Component->SetVisibility(!bHide, true);
			Component->SetHiddenInGame(bHide, true);
			Component->SetCastShadow(!bHide);
		}
	}
	bHidSource = bHide;
}

FVector UCrabCutoutSubsystem::CameraLocation() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return FVector::ZeroVector;
	}
	if (APlayerController* Controller = UGameplayStatics::GetPlayerController(World, 0))
	{
		FVector Location;
		FRotator Rotation;
		Controller->GetPlayerViewPoint(Location, Rotation);
		return Location;
	}
	return FVector::ZeroVector;
}

bool UCrabCutoutSubsystem::ReadAnimal(
	int32 Index,
	FVector& Location,
	float& FaceYaw,
	float& SizeCm,
	float& Phase,
	float& Gait,
	float& Speed,
	float& Fear,
	int32& State) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}

	ALandWildlifeManager* Manager = nullptr;
	for (TActorIterator<ALandWildlifeManager> It(World); It; ++It)
	{
		Manager = *It;
		break;
	}
	if (!Manager || Index < 0 || Index >= Manager->GetAnimalCount())
	{
		return false;
	}

	const FLandAnimalInfo Info = Manager->GetAnimal(Index);
	Location = Info.Location;
	FaceYaw = Info.Yaw;
	Speed = Info.Speed;
	Fear = Info.Fear;
	State = int32(Info.State);
	SizeCm = 64.f;
	Phase = 0.f;
	Gait = 0.f;

	float BestDist = TNumericLimits<float>::Max();
	TArray<UInstancedStaticMeshComponent*> Components;
	Manager->GetComponents<UInstancedStaticMeshComponent>(Components);
	for (UInstancedStaticMeshComponent* Component : Components)
	{
		if (!IsCrabBody(Component))
		{
			continue;
		}
		const int32 Count = Component->GetInstanceCount();
		const int32 Stride = FMath::Max(Component->NumCustomDataFloats, 0);
		for (int32 Slot = 0; Slot < Count; ++Slot)
		{
			FTransform Xf;
			if (!Component->GetInstanceTransform(Slot, Xf, true))
			{
				continue;
			}
			const float Dist = FVector::DistSquared(Xf.GetLocation(), Location);
			if (Dist >= BestDist)
			{
				continue;
			}
			BestDist = Dist;
			FaceYaw = Xf.Rotator().Yaw;
			SizeCm = FMath::Max(Xf.GetScale3D().X * 32.f, 8.f);
			if (Stride >= 4 && Component->PerInstanceSMCustomData.Num() >= (Slot + 1) * Stride)
			{
				const int32 Base = Slot * Stride;
				Phase = Component->PerInstanceSMCustomData[Base + 0];
				Gait = Component->PerInstanceSMCustomData[Base + 1];
			}
		}
	}
	return BestDist < 25.f || BestDist == TNumericLimits<float>::Max();
}

void UCrabCutoutSubsystem::SyncRigs()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	ALandWildlifeManager* Manager = nullptr;
	for (TActorIterator<ALandWildlifeManager> It(World); It; ++It)
	{
		Manager = *It;
		break;
	}
	if (!Manager)
	{
		return;
	}

	const int32 Count = Manager->GetAnimalCount();
	const FVector ViewLocation = CameraLocation();

	while (Rigs.Num() < Count)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Spawn.ObjectFlags |= RF_Transient;
		ACrabCutoutRig* Rig = World->SpawnActor<ACrabCutoutRig>(ACrabCutoutRig::StaticClass(), FTransform::Identity, Spawn);
		if (!Rig)
		{
			break;
		}
		Rig->Build(Plane, ShadowMat, IdleMat, ScuttleAMat, ScuttleBMat, AlertMat, ThreatMat, RetreatMat);
		Rigs.Add(Rig);
	}

	for (int32 Index = 0; Index < Rigs.Num(); ++Index)
	{
		ACrabCutoutRig* Rig = Rigs[Index];
		if (!Rig)
		{
			continue;
		}
		if (Index >= Count)
		{
			Rig->SetActorHiddenInGame(true);
			continue;
		}

		FVector Location;
		float FaceYaw, SizeCm, Phase, Gait, Speed, Fear;
		int32 State = 0;
		if (!ReadAnimal(Index, Location, FaceYaw, SizeCm, Phase, Gait, Speed, Fear, State))
		{
			Rig->SetActorHiddenInGame(true);
			continue;
		}
		Rig->SetActorHiddenInGame(false);
		FVector Grounded = Location;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(CrabCutoutGround), true);
		Params.AddIgnoredActor(Rig);
		if (World->LineTraceSingleByChannel(
				Hit,
				Location + FVector(0.f, 0.f, 120.f),
				Location - FVector(0.f, 0.f, 120.f),
				ECC_Visibility,
				Params))
		{
			Grounded.Z = Hit.ImpactPoint.Z;
		}
		Rig->Pose(Grounded, FaceYaw, SizeCm, Phase, Gait, Speed, Fear, State, ViewLocation);
	}
}

void UCrabCutoutSubsystem::ClearRigs()
{
	for (ACrabCutoutRig* Rig : Rigs)
	{
		if (Rig)
		{
			Rig->Destroy();
		}
	}
	Rigs.Reset();
}
