#include "LandWildlifeManager.h"

#include "BuoyancyComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Modules/ModuleManager.h"
#include "UObject/ConstructorHelpers.h"
#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, LandWildlife)
DEFINE_LOG_CATEGORY_STATIC(LogLandWildlife, Log, All);

namespace LandImpl
{
	constexpr int32 NumData = 4; // phase, gait, forage, look

	FVector Dir(float YawDeg)
	{
		float S, C;
		FMath::SinCos(&S, &C, FMath::DegreesToRadians(YawDeg));
		return FVector(C, S, 0);
	}
	float YawOf(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
	float Delta(float From, float To) { return FMath::FindDeltaAngleDegrees(From, To); }
	float Ease(float Rate, float Dt) { return 1.f - FMath::Exp(-Rate * Dt); }
	float Dist2D(const FVector& A, const FVector& B) { return FVector::Dist2D(A, B); }
	bool RockName(const FString& S)
	{
		return S.Contains(TEXT("Rock")) || S.Contains(TEXT("Boulder")) || S.Contains(TEXT("Pebble")) || S.Contains(TEXT("Cliff"));
	}
	bool SoftVegetationName(const FString& S)
	{
		if (S.Contains(TEXT("Tree")) || S.Contains(TEXT("Palm")) || RockName(S))
		{
			return false;
		}
		return S.Contains(TEXT("Fern")) || S.Contains(TEXT("Bush")) || S.Contains(TEXT("Flower"))
			|| S.Contains(TEXT("Hibiscus")) || S.Contains(TEXT("Banana")) || S.Contains(TEXT("Broadleaf"))
			|| S.Contains(TEXT("Reed")) || S.Contains(TEXT("Vine")) || S.Contains(TEXT("Grass"))
			|| S.Contains(TEXT("Plant")) || S.Contains(TEXT("Creeper"));
	}
}
using namespace LandImpl;

ALandWildlifeManager::ALandWildlifeManager()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ALandWildlifeManager::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (GetWorld() && GetWorld()->WorldType == EWorldType::Editor && Population)
	{
		Rebuild();
	}
}

void ALandWildlifeManager::BeginPlay()
{
	Super::BeginPlay();
	Rebuild();
}

void ALandWildlifeManager::Clear()
{
	for (UInstancedStaticMeshComponent* C : Components)
	{
		if (C) C->DestroyComponent();
	}
	Components.Reset(); Height.Reset(); SlopeZ.Reset(); Walkable.Reset();
	Shelters.Reset(); Kinds.Reset(); Animals.Reset(); Batches.Reset(); Sleeping.Reset();
	ClearFootprints();
	Threats.RemoveAll([](const FLandDisturbance& B) { return !B.bVirtual; });
	Stats = FLandStats();
	Clock = 0; Decisions = 0; DecisionWindow = 0; SleepClock = 0; PrintClock = 0;
	PairStamps = 0; PairNudges = 0; PairSkips = 0; GaitStamps = 0;
}

int32 ALandWildlifeManager::Cell(const FVector& P) const
{
	if (SizeX < 2 || SizeY < 2) return INDEX_NONE;
	const int32 X = FMath::FloorToInt((P.X - Origin.X) / CellSize);
	const int32 Y = FMath::FloorToInt((P.Y - Origin.Y) / CellSize);
	if (X < 0 || Y < 0 || X >= SizeX || Y >= SizeY) return INDEX_NONE;
	return Y * SizeX + X;
}

FVector ALandWildlifeManager::CellCenter(int32 C) const
{
	return FVector(Origin.X + (C % SizeX + 0.5f) * CellSize, Origin.Y + (C / SizeX + 0.5f) * CellSize, 0);
}

bool ALandWildlifeManager::WalkableCell(int32 C) const
{
	return Walkable.IsValidIndex(C) && Walkable[C] != 0;
}

bool ALandWildlifeManager::HeightSampleValid(int32 X, int32 Y) const
{
	if (X < 0 || Y < 0 || X >= SizeX || Y >= SizeY) return false;
	const int32 C = Y * SizeX + X;
	if (!Height.IsValidIndex(C) || !WalkableCell(C)) return false;
	// Missed bake traces store Water - 500. Do not blend those or rock-top cells.
	return Height[C] > Water - 400.f;
}

float ALandWildlifeManager::GroundZ(const FVector& P) const
{
	const int32 C = Cell(P);
	const bool bHaveCell = Height.IsValidIndex(C);
	const float Fallback = bHaveCell && Height[C] > Water - 400.f ? Height[C] : Water;
	if (SizeX < 2 || SizeY < 2 || CellSize <= 0.f) return Fallback;

	// Heights are baked at cell centres. Blend the four surrounding samples so
	// Z stays continuous across the 50 cm cell boundaries.
	const float Fx = (P.X - Origin.X) / CellSize - 0.5f;
	const float Fy = (P.Y - Origin.Y) / CellSize - 0.5f;
	const int32 X0 = FMath::FloorToInt(Fx);
	const int32 Y0 = FMath::FloorToInt(Fy);
	const float Tx = Fx - float(X0);
	const float Ty = Fy - float(Y0);

	float WeightSum = 0.f;
	float HeightSum = 0.f;
	int32 Valid = 0;
	for (int32 Iy = 0; Iy < 2; ++Iy)
	{
		for (int32 Ix = 0; Ix < 2; ++Ix)
		{
			const int32 X = X0 + Ix;
			const int32 Y = Y0 + Iy;
			if (!HeightSampleValid(X, Y)) continue;
			const float Weight = (Ix == 0 ? 1.f - Tx : Tx) * (Iy == 0 ? 1.f - Ty : Ty);
			WeightSum += Weight;
			HeightSum += Weight * Height[Y * SizeX + X];
			++Valid;
		}
	}

	if (Valid == 4) return HeightSum;
	if (Valid > 0 && WeightSum > KINDA_SMALL_NUMBER) return HeightSum / WeightSum;
	return Fallback;
}

bool ALandWildlifeManager::Prepare()
{
	if (!Population || Population->Placements.IsEmpty()) return false;
	UWorld* World = GetWorld();
	const FVector Probe = Population->Placements[0].Center;
	Water = Probe.Z;
	if (bUseNativeWater)
	{
		for (TActorIterator<AWaterBody> It(World); It; ++It)
		{
			const UWaterBodyComponent* Body = It->GetWaterBodyComponent();
			if (!Body) continue;
			auto Q = Body->TryQueryWaterInfoClosestToWorldLocation(Probe, EWaterBodyQueryFlags::ComputeLocation);
			if (Q.HasValue() && !Q.GetValue().IsInExclusionVolume())
			{
				Water = Q.GetValue().GetWaterPlaneLocation().Z;
				break;
			}
		}
	}
	BakeHabitat();
	CollectShelters();
	return Walkable.Contains(1);
}

const ULandHabitatDefinition* ALandWildlifeManager::HabitatOf(const FLandPlacement& P) const
{
	if (P.Habitat) return P.Habitat.Get();
	return P.Species ? P.Species->Habitat.Get() : nullptr;
}

void ALandWildlifeManager::BakeHabitat()
{
	FBox2D Box(ForceInit);
	const ULandHabitatDefinition* Home = nullptr;
	for (const FLandPlacement& P : Population->Placements)
	{
		const float R = (P.Radius > 0 ? P.Radius : 800.f) + 400.f;
		Box += FVector2D(P.Center) - R;
		Box += FVector2D(P.Center) + R;
		if (!Home) Home = HabitatOf(P);
	}
	const float MinAbove = Home ? Home->HeightRange.X : 8.f;
	const float MaxAbove = Home ? Home->HeightRange.Y : 280.f;
	const float MinSlopeZ = FMath::Cos(FMath::DegreesToRadians(Home ? Home->MaxSlopeDegrees : 28.f));
	Origin = Box.Min;
	CellSize = FMath::Max(CellSize, 40.f);
	SizeX = FMath::CeilToInt(Box.GetSize().X / CellSize) + 1;
	SizeY = FMath::CeilToInt(Box.GetSize().Y / CellSize) + 1;
	const int32 N = SizeX * SizeY;
	Height.SetNum(N); SlopeZ.SetNum(N); Walkable.SetNum(N);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(LandBake), true, this);
	for (TActorIterator<AWaterBody> It(GetWorld()); It; ++It) Params.AddIgnoredActor(*It);
	// Soft vegetation collision must not become a walking surface. Keep the
	// meshes collidable for other gameplay, but bake the ground underneath.
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const FString Label = It->GetActorLabel();
		const FString Name = It->GetName();
		bool bSoft = SoftVegetationName(Label) || SoftVegetationName(Name);
		if (!bSoft)
		{
			TArray<UStaticMeshComponent*> Meshes;
			It->GetComponents<UStaticMeshComponent>(Meshes);
			for (UStaticMeshComponent* MeshComp : Meshes)
			{
				if (MeshComp && MeshComp->GetStaticMesh() && SoftVegetationName(MeshComp->GetStaticMesh()->GetName()))
				{
					bSoft = true;
					break;
				}
			}
		}
		if (bSoft || It->GetClass()->GetName().Contains(TEXT("InstancedFoliage")))
		{
			Params.AddIgnoredActor(*It);
		}
	}

	for (int32 i = 0; i < N; ++i)
	{
		FVector C = CellCenter(i);
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, FVector(C.X, C.Y, Water + 2500), FVector(C.X, C.Y, Water - 2500), ECC_WorldStatic, Params);
		Height[i] = bHit ? Hit.ImpactPoint.Z : Water - 500.f;
		SlopeZ[i] = bHit ? Hit.ImpactNormal.Z : 0.f;
		Walkable[i] = 0;
		if (!bHit) continue;
		const float Above = Height[i] - Water;
		if (Above < MinAbove || Above > MaxAbove) continue;
		if (SlopeZ[i] < MinSlopeZ) continue;
		if (AActor* A = Hit.GetActor())
		{
			const FString Label = A->GetActorLabel();
			if (RockName(Label) || RockName(A->GetName()))
			{
				// Stay beside rocks, not on their tops.
				continue;
			}
		}
		Walkable[i] = 1;
	}
}

void ALandWildlifeManager::CollectShelters()
{
	Shelters.Reset();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const FString Label = It->GetActorLabel();
		if (!RockName(Label)) continue;
		FVector O, E;
		It->GetActorBounds(true, O, E);
		if (O.Z - E.Z > Water + 380.f) continue;
		FLandShelter S;
		S.Label = FName(*Label);
		S.Location = FVector(O.X, O.Y, GroundZ(O));
		S.Radius = FMath::Clamp(FMath::Max(E.X, E.Y) * 0.85f, 50.f, 280.f);
		Shelters.Add(S);
	}
}

float ALandWildlifeManager::HabitatScore(const FLandKind& K, const FVector& P) const
{
	if (!K.Home) return 0.f;
	const float Above = GroundZ(P) - Water;
	const float Span = FMath::Max(K.Home->HeightRange.Y - K.Home->HeightRange.X, 1.f);
	const float Shore = 1.f - FMath::Clamp((Above - K.Home->HeightRange.X) / Span, 0.f, 1.f);
	float BestRock = 800.f;
	for (int32 i : K.Shelters)
	{
		BestRock = FMath::Min(BestRock, Dist2D(P, Shelters[i].Location));
	}
	const float Rock = 1.f - FMath::Clamp(BestRock / 800.f, 0.f, 1.f);
	return K.Home->ShoreAffinity * Shore + K.Home->RockAffinity * Rock;
}

bool ALandWildlifeManager::NearestWalkable(const FLandKind& K, FVector& P, float Reach) const
{
	if (WalkableCell(Cell(P)) && Dist2D(P, FVector(K.Center, 0)) <= K.Radius + 80.f)
	{
		P.Z = GroundZ(P);
		return true;
	}
	float Best = Reach;
	FVector Pick = P;
	bool bFound = false;
	const int32 Steps = 48;
	for (int32 i = 0; i < Steps; ++i)
	{
		const float Ang = i * 137.5f;
		const float Rad = Reach * FMath::Sqrt((i + 0.5f) / Steps);
		FVector Q = FVector(K.Center, 0) + Dir(Ang) * Rad;
		if (!WalkableCell(Cell(Q))) continue;
		const float D = Dist2D(P, Q);
		if (D < Best) { Best = D; Pick = Q; bFound = true; }
	}
	if (!bFound) return false;
	Pick.Z = GroundZ(Pick);
	P = Pick;
	return true;
}

bool ALandWildlifeManager::PickWander(FLandAnimal& A)
{
	const FLandKind& K = Kinds[A.Kind];
	for (int32 i = 0; i < 12; ++i)
	{
		FVector P = A.Pos + Dir(Rng.FRandRange(-180, 180)) * Rng.FRandRange(80.f, 280.f);
		if (Dist2D(P, FVector(K.Center, 0)) > K.Radius) continue;
		if (!WalkableCell(Cell(P))) continue;
		P.Z = GroundZ(P);
		A.Target = P;
		return true;
	}
	FVector Home = FVector(K.Center, 0);
	if (NearestWalkable(K, Home, K.Radius)) { A.Target = Home; return true; }
	return false;
}

bool ALandWildlifeManager::PickShelter(FLandAnimal& A)
{
	const FLandKind& K = Kinds[A.Kind];
	int32 Best = INDEX_NONE;
	float BestD = K.Mind->ShelterRange;
	for (int32 i : K.Shelters)
	{
		const float D = Dist2D(A.Pos, Shelters[i].Location);
		if (D < BestD) { BestD = D; Best = i; }
	}
	if (Best == INDEX_NONE) return false;
	const FLandShelter& S = Shelters[Best];
	FVector Away = (S.Location - A.Threat).GetSafeNormal2D();
	if (Away.IsNearlyZero()) Away = (S.Location - A.Pos).GetSafeNormal2D();
	FVector Hide = S.Location + Away * (S.Radius + 28.f);
	if (!NearestWalkable(K, Hide, 220.f))
	{
		Hide = S.Location - Away * (S.Radius + 28.f);
		if (!NearestWalkable(K, Hide, 220.f)) return false;
	}
	A.ShelterIndex = Best;
	A.Shelter = Hide;
	A.Target = Hide;
	return true;
}

void ALandWildlifeManager::Rebuild(float PopulationScale)
{
	Clear();
	if (!Prepare())
	{
		UE_LOG(LogLandWildlife, Warning, TEXT("No walkable beach habitat"));
		return;
	}
	Rng.Initialize(Population->Seed);
	TMap<TPair<const UStaticMesh*, const UMaterialInterface*>, int32> BatchOf;
	int32 Spawned = 0;
	const int32 Cap = FMath::Max(1, Population->MaxAnimals);

	auto BatchFor = [&](const ULandSpecies* Sp, int32 Variant)
	{
		UStaticMesh* Mesh = Sp->Mesh.Get();
		UMaterialInterface* M = Sp->Variants.IsValidIndex(Variant) ? Sp->Variants[Variant].Get() : nullptr;
		if (bDebugMeshes)
		{
			Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
			M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		}
		const TPair<const UStaticMesh*, const UMaterialInterface*> Key(Mesh, M);
		if (int32* Found = BatchOf.Find(Key)) return *Found;
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetMobility(EComponentMobility::Movable);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(RootComponent);
		C->SetStaticMesh(Mesh);
		if (M) C->SetMaterial(0, M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(Sp->bCastShadow);
		C->bAffectDynamicIndirectLighting = false;
		C->SetCullDistances(0, int32(Sp->CullDistance));
		C->NumCustomDataFloats = NumData;
		C->RegisterComponent();
		Components.Add(C);
		Batches.AddDefaulted();
		BatchOf.Add(Key, Batches.Num() - 1);
		return Batches.Num() - 1;
	};

	for (const FLandPlacement& P : Population->Placements)
	{
		const ULandSpecies* Sp = P.Species;
		if (!Sp || !Sp->Mesh || P.Count <= 0) continue;
		FLandKind K;
		K.Species = Sp;
		K.Move = P.Movement ? P.Movement.Get() : Sp->Movement.Get();
		K.Mind = P.Behaviour ? P.Behaviour.Get() : Sp->Behaviour.Get();
		K.Home = P.Habitat ? P.Habitat.Get() : Sp->Habitat.Get();
		if (!K.Move || !K.Mind || !K.Home)
		{
			UE_LOG(LogLandWildlife, Warning, TEXT("%s is missing a profile"), *Sp->GetName());
			continue;
		}
		K.Label = P.Label;
		K.Radius = P.Radius > 0 ? P.Radius : K.Home->DefaultRadius;
		K.Center = FVector2D(P.Center);
		FVector Home = P.Center;
		if (!NearestWalkable(K, Home, K.Radius))
		{
			UE_LOG(LogLandWildlife, Warning, TEXT("No walkable ground for %s"), *P.Label.ToString());
			continue;
		}
		K.Center = FVector2D(Home);
		for (int32 i = 0; i < Shelters.Num(); ++i)
			if (FVector2D::Distance(K.Center, FVector2D(Shelters[i].Location)) < K.Radius + K.Mind->ShelterRange)
				K.Shelters.Add(i);
		const int32 KindIndex = Kinds.Add(MoveTemp(K));
		const FLandKind& Kind = Kinds[KindIndex];
		const int32 Count = FMath::Max(1, FMath::RoundToInt(P.Count * PopulationScale));
		for (int32 n = 0; n < Count && Spawned < Cap; ++n, ++Spawned)
		{
			const int32 Variant = P.Variant >= 0 ? P.Variant : (Sp->Variants.Num() ? Rng.RandHelper(Sp->Variants.Num()) : -1);
			FLandAnimal& A = Animals.AddDefaulted_GetRef();
			A.Kind = KindIndex;
			A.Pos = Home;
			float BestScore = -1.f;
			for (int32 Try = 0; Try < 10; ++Try)
			{
				FVector Candidate = Home + Dir(Rng.FRandRange(-180, 180)) * Rng.FRandRange(20.f, Kind.Radius * 0.55f);
				if (!NearestWalkable(Kind, Candidate, Kind.Radius)) continue;
				const float Score = HabitatScore(Kind, Candidate) + Rng.FRand() * 0.08f;
				if (Score > BestScore) { BestScore = Score; A.Pos = Candidate; }
			}
			NearestWalkable(Kind, A.Pos, Kind.Radius);
			A.Yaw = A.Face = Rng.FRandRange(-180, 180);
			A.Seed = Rng.FRandRange(0, 100);
			A.Nerve = 0.82f + 0.36f * FMath::Frac(A.Seed * 5.17f);
			A.Size = Sp->Size * Rng.FRandRange(1 - Sp->SizeVariation, 1 + Sp->SizeVariation);
			A.Phase = Rng.FRandRange(0, UE_TWO_PI);
			A.ThinkClock = Rng.FRand() / DecisionRate;
			A.Batch = BatchFor(Sp, Variant);
			FLandBatch& B = Batches[A.Batch];
			A.Slot = B.Transforms.Add(FTransform::Identity);
			B.Data.AddZeroed(NumData);
			A.LastPrint = A.Pos;
			A.PrintTravel = Rng.FRandRange(0.f, FootprintStride);
			A.LastPhase = A.Phase;
			A.PrintStep = Rng.RandHelper(2);
			Enter(A, ELandState::Pause, Rand(Kind.Mind->PauseTime));
			PickWander(A);
		}
	}

	Sleeping.Init(false, Kinds.Num());
	for (int32 b = 0; b < Batches.Num(); ++b) Components[b]->AddInstances(Batches[b].Transforms, false, true, false);
	PrepareFootprints();

	if (GetWorld()->IsGameWorld())
	{
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if ((bAvoidBuoyantActors && It->FindComponentByClass<UBuoyancyComponent>()) || (!DisturbanceTag.IsNone() && It->ActorHasTag(DisturbanceTag)))
			{
				FVector O, E;
				It->GetActorBounds(true, O, E);
				AddDisturbance(*It, FMath::Clamp(float(FMath::Max(E.X, E.Y)) * 0.6f, 80.f, 1500.f));
			}
		}
	}
	Upload();
	UE_LOG(LogLandWildlife, Log, TEXT("Spawned %d animals, %d walkable cells, %d shelters"), Animals.Num(), GetStats().WalkableCells, Shelters.Num());
}

void ALandWildlifeManager::AddDisturbance(AActor* Actor, float Radius)
{
	if (!Actor || Threats.ContainsByPredicate([Actor](const FLandDisturbance& B) { return B.Actor == Actor; })) return;
	FLandDisturbance& B = Threats.AddDefaulted_GetRef();
	B.Actor = Actor; B.Pos = Actor->GetActorLocation(); B.Radius = Radius;
}

void ALandWildlifeManager::RemoveDisturbance(AActor* Actor)
{
	Threats.RemoveAll([Actor](const FLandDisturbance& B) { return !B.bVirtual && B.Actor == Actor; });
}

void ALandWildlifeManager::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bPaused || Animals.IsEmpty()) return;
	MoveDriven(FMath::Min(Dt, 0.1f));
	SleepClock -= Dt;
	if (SleepClock <= 0)
	{
		SleepClock = 1.f;
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			FVector Eye; FRotator Rot;
			PC->GetPlayerViewPoint(Eye, Rot);
			for (int32 k = 0; k < Kinds.Num(); ++k)
				Sleeping[k] = SleepDistance > 0 && FVector2D::Distance(FVector2D(Eye), Kinds[k].Center) > SleepDistance + Kinds[k].Radius;
		}
	}
	FootprintSample = 0.f;
	const double T0 = FPlatformTime::Seconds();
	Step(FMath::Min(Dt, 0.1f));
	const double T1 = FPlatformTime::Seconds();
	Upload();
	const double T2 = FPlatformTime::Seconds();
	UpdateFootprints(FMath::Min(Dt, 0.1f));
	const double T3 = FPlatformTime::Seconds();
	Stats.SimulationMs = FMath::Lerp(Stats.SimulationMs, float((T1 - T0) * 1000), 0.05f);
	Stats.UploadMs = FMath::Lerp(Stats.UploadMs, float((T2 - T1) * 1000), 0.05f);
	Stats.FootprintMs = FMath::Lerp(Stats.FootprintMs, float((T3 - T2) * 1000) + FootprintSample, 0.05f);
	Stats.PairStamps = PairStamps;
	Stats.PairNudges = PairNudges;
	Stats.PairSkips = PairSkips;
	Stats.GaitStamps = GaitStamps;
	if (bDrawDebug) DrawDebug();
}

void ALandWildlifeManager::SetDebugMeshes(bool bEnabled)
{
	if (bDebugMeshes == bEnabled) return;
	bDebugMeshes = bEnabled;
	Rebuild();
}

void ALandWildlifeManager::SetFootprintsEnabled(bool bEnabled)
{
	bEnableFootprints = bEnabled;
	Rebuild();
}

void ALandWildlifeManager::SetSeparationEnabled(bool bEnabled)
{
	bEnableSeparation = bEnabled;
}

int32 ALandWildlifeManager::GetFootprintCount() const
{
	return LivePrints;
}

void ALandWildlifeManager::DrawDebug() const
{
	UWorld* World = GetWorld();
	if (!World) return;
	const FLandStats S = GetStats();
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(14100, 0.f, FColor::Green,
			FString::Printf(TEXT("LandWildlife animals=%d batches=%d walkable=%d shelters=%d retreat=%d shelter=%d prints=%d"),
				S.Animals, S.Batches, S.WalkableCells, S.Shelters, S.Retreating, S.Sheltering, LivePrints));
	}
	for (const FLandAnimal& A : Animals)
	{
		DrawDebugSphere(World, A.Pos + FVector(0, 0, 18), 22.f, 10, FColor::Red, false, -1.f, 0, 1.5f);
	}
}

void ALandWildlifeManager::Advance(float Seconds)
{
	TGuardValue<bool> Guard(bTesting, true);
	for (float t = 0; t < Seconds; t += 1 / 30.f) { MoveDriven(1 / 30.f); Step(1 / 30.f); }
	Upload();
}

void ALandWildlifeManager::MoveDriven(float Dt)
{
	AActor* A = Driven.Get();
	if (!A) return;
	FVector P = A->GetActorLocation();
	FVector To = DriveTo - P; To.Z = 0;
	if (To.Size() <= DriveVel.Size() * Dt) DriveVel = FVector::ZeroVector;
	P += DriveVel * Dt;
	A->SetActorLocationAndRotation(P, DriveVel.IsZero() ? A->GetActorRotation() : DriveVel.Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
	for (FLandDisturbance& B : Threats) if (B.Actor == A) { B.Pos = P; B.Vel = DriveVel; }
}

void ALandWildlifeManager::UpdateDisturbances(float Dt)
{
	for (int32 i = Threats.Num() - 1; i >= 0; --i)
	{
		FLandDisturbance& B = Threats[i];
		if (B.bVirtual) { B.Pos += B.Vel * Dt; continue; }
		AActor* A = B.Actor.Get();
		if (!A) { Threats.RemoveAt(i); continue; }
		if (bTesting || A == Driven.Get()) continue;
		const FVector P = A->GetActorLocation();
		FVector V = (P - B.Pos) / FMath::Max(Dt, 1e-4f);
		V.Z = 0;
		if (V.Size() > 5000) V = FVector::ZeroVector;
		B.Vel = FMath::Lerp(B.Vel, V, Ease(6.f, Dt));
		B.Pos = P;
	}
}

void ALandWildlifeManager::Enter(FLandAnimal& A, ELandState State, float Limit)
{
	A.State = State;
	A.StateTime = 0;
	A.StateLimit = Limit;
}

void ALandWildlifeManager::Sense(FLandAnimal& A, float Dt)
{
	const FLandKind& K = Kinds[A.Kind];
	const ULandBehaviourProfile& M = *K.Mind;
	A.Ignore -= Dt;
	A.bThreat = false;
	float Closest = 1.f;
	if (A.Ignore <= 0)
	{
		for (const FLandDisturbance& B : Threats)
		{
			const float Sp = B.Vel.Size2D();
			if (Sp < MinDisturbanceSpeed) continue;
			FVector From = B.Pos, To = B.Pos + B.Vel * 1.1f, P = A.Pos;
			From.Z = To.Z = P.Z = 0;
			const FVector Near = FMath::ClosestPointOnSegment(P, From, To);
			const float R = (M.Awareness * A.Nerve + B.Radius) * (A.Fear > 0.2f ? 1.2f : 1.f);
			const float D = Dist2D(P, Near) / FMath::Max(R, 1.f);
			if (D < Closest) { Closest = D; A.bThreat = true; A.Threat = B.Pos; }
		}
	}

	if (A.bThreat)
	{
		if (A.State != ELandState::Retreat && A.State != ELandState::Shelter)
		{
			if (A.Alarm < 0) A.Alarm = Rand(M.ReactionDelay) * (0.45f + Closest);
			A.Alarm -= Dt;
			if (A.Alarm > 0) return;
			A.RetreatTime = 0;
			const bool bHide = Rng.FRand() < M.ShelterChance && PickShelter(A);
			if (!bHide)
			{
				FVector Away = (A.Pos - A.Threat).GetSafeNormal2D();
				A.Target = A.Pos + Away * 280.f;
				NearestWalkable(K, A.Target, 260.f);
			}
			Enter(A, ELandState::Retreat, M.MaxRetreatTime);
		}
		A.Fear = 1;
	}
	else
	{
		A.Alarm = -1;
		A.Fear = FMath::Max(0.f, A.Fear - Dt / FMath::Max(M.CalmDownTime, 0.1f));
	}

	if (A.State != ELandState::Retreat && A.State != ELandState::Shelter) return;
	A.RetreatTime += Dt;
	if (A.RetreatTime > M.MaxRetreatTime) { A.Ignore = 5; A.Fear = 0; A.bThreat = false; }
	if (A.Fear <= 0)
	{
		Enter(A, ELandState::Wander, Rand(M.BurstTime));
		PickWander(A);
		return;
	}
	if (A.State == ELandState::Retreat && Dist2D(A.Pos, A.Target) < 36.f)
	{
		if (A.ShelterIndex != INDEX_NONE) Enter(A, ELandState::Shelter, Rand(M.ShelterHold));
		else Enter(A, ELandState::Pause, 0.6f);
	}
	if (A.State == ELandState::Shelter && A.bThreat && Dist2D(A.Threat, A.Pos) < 140.f && A.StateTime > 1.2f)
	{
		A.ShelterIndex = INDEX_NONE;
		FVector Away = (A.Pos - A.Threat).GetSafeNormal2D();
		A.Target = A.Pos + Away * 240.f;
		NearestWalkable(K, A.Target, 220.f);
		Enter(A, ELandState::Retreat, M.MaxRetreatTime);
	}
}

void ALandWildlifeManager::Think(FLandAnimal& A)
{
	++Decisions;
	const FLandKind& K = Kinds[A.Kind];
	const ULandBehaviourProfile& M = *K.Mind;
	if (A.State == ELandState::Retreat || A.State == ELandState::Shelter) return;
	if (A.StateTime < A.StateLimit) return;

	if (A.State == ELandState::Wander)
	{
		if (Rng.FRand() < M.ForageChance) Enter(A, ELandState::Forage, Rand(M.ForageTime));
		else Enter(A, ELandState::Pause, Rand(M.PauseTime));
		return;
	}
	Enter(A, ELandState::Wander, Rand(M.BurstTime));
	PickWander(A);
}

void ALandWildlifeManager::ApplySeparation(FLandAnimal& A, int32 Index)
{
	if (!bEnableSeparation || Animals.Num() < 2) return;
	const uint64 T0 = FPlatformTime::Cycles64();
	const FVector Fwd = Dir(A.Yaw);
	FVector Push = FVector::ZeroVector;
	float Weight = 0.f;

	if (bImprovedSeparation)
	{
		const float Social = FMath::Max(SocialRadius, PersonalRadius + 8.f);
		const float Personal = FMath::Max(PersonalRadius, 24.f);
		const float Lookahead = 0.30f;
		const FVector PredA = A.Pos + Fwd * A.Speed * Lookahead;
		for (int32 j = 0; j < Animals.Num(); ++j)
		{
			if (j == Index) continue;
			const FLandAnimal& B = Animals[j];
			if (Asleep(B.Kind)) continue;
			const FVector PredB = B.Pos + Dir(B.Yaw) * B.Speed * Lookahead;
			const float NowD = Dist2D(A.Pos, B.Pos);
			const float PredD = Dist2D(PredA, PredB);
			const float D = FMath::Min(NowD, PredD);
			if (D >= Social) continue;
			FVector Away = (NowD <= PredD ? A.Pos - B.Pos : PredA - PredB);
			Away.Z = 0.f;
			if (Away.SizeSquared2D() < 0.16f)
			{
				Away = Dir(A.Seed * 17.f + float(Index) * 41.f);
			}
			else
			{
				Away = Away.GetSafeNormal2D();
			}
			const float Close = 1.f - D / Social;
			float W = Close * Close;
			if (D > Personal) W *= 0.42f;
			const bool bClosing = A.Speed > 6.f && FVector::DotProduct(Fwd, Away) < 0.25f;
			if (bClosing) W *= 1.12f;
			if (bClosing && FVector::DotProduct(Fwd, -Away) > 0.62f)
			{
				const float SideSign = (Index < j) ? 1.f : -1.f;
				Push += Dir(A.Yaw + 90.f) * SideSign * W * 0.8f;
			}
			Push += Away * W;
			Weight += W;
		}
	}
	else
	{
		const float Radius = FMath::Max(SeparationRadius, 28.f);
		for (int32 j = 0; j < Animals.Num(); ++j)
		{
			if (j == Index) continue;
			const FLandAnimal& B = Animals[j];
			if (Asleep(B.Kind)) continue;
			const float D = Dist2D(A.Pos, B.Pos);
			if (D >= Radius) continue;
			FVector Away = A.Pos - B.Pos;
			Away.Z = 0.f;
			if (D < 0.4f)
			{
				Away = Dir(A.Seed * 17.f + float(Index) * 41.f);
			}
			else
			{
				Away /= D;
			}
			const float Close = 1.f - D / Radius;
			float W = Close * Close;
			const bool bClosing = A.Speed > 6.f && FVector::DotProduct(Fwd, Away) < 0.2f;
			if (bClosing) W *= 1.2f;
			if (bClosing && FVector::DotProduct(Fwd, -Away) > 0.68f)
			{
				const float SideSign = (Index < j) ? 1.f : -1.f;
				Push += Dir(A.Yaw + 90.f) * SideSign * W * 0.9f;
			}
			Push += Away * W;
			Weight += W;
		}
	}

	if (Weight <= 0.02f || Push.IsNearlyZero())
	{
		SeparationSample += float(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0));
		return;
	}

	float Scale = FMath::Clamp(SeparationStrength, 0.15f, 1.1f);
	if (A.State == ELandState::Retreat) Scale *= bImprovedSeparation ? 0.74f : 0.7f;
	if (A.State == ELandState::Shelter) Scale *= bImprovedSeparation ? 0.16f : 0.18f;
	float NearHide = 1.f;
	if (A.ShelterIndex != INDEX_NONE && Shelters.IsValidIndex(A.ShelterIndex))
	{
		NearHide = FMath::Clamp(Dist2D(A.Pos, Shelters[A.ShelterIndex].Location) / 150.f, bImprovedSeparation ? 0.34f : 0.3f, 1.f);
	}
	else
	{
		float Best = 220.f;
		for (const FLandShelter& S : Shelters)
		{
			Best = FMath::Min(Best, Dist2D(A.Pos, S.Location));
		}
		NearHide = FMath::Clamp(Best / 160.f, bImprovedSeparation ? 0.40f : 0.42f, 1.f);
	}

	FVector Desired = Fwd + Push.GetSafeNormal() * Scale * NearHide * FMath::Clamp(Weight, 0.f, bImprovedSeparation ? 1.2f : 1.35f);
	Desired.Z = 0.f;
	if (!Desired.IsNearlyZero())
	{
		const float Want = YawOf(Desired);
		A.Yaw += FMath::Clamp(Delta(A.Yaw, Want), -24.f, 24.f);
	}
	SeparationSample += float(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0));
}

void ALandWildlifeManager::ResolvePersonalSpace()
{
	if (!bEnableSeparation || !bImprovedSeparation || Animals.Num() < 2) return;
	const uint64 T0 = FPlatformTime::Cycles64();
	TArray<FVector, TInlineAllocator<64>> Shift;
	Shift.Init(FVector::ZeroVector, Animals.Num());

	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (int32 i = 0; i < Animals.Num(); ++i)
		{
			FLandAnimal& A = Animals[i];
			if (Asleep(A.Kind)) continue;
			for (int32 j = i + 1; j < Animals.Num(); ++j)
			{
				FLandAnimal& B = Animals[j];
				if (Asleep(B.Kind)) continue;
				const FVector PosA = A.Pos + Shift[i];
				const FVector PosB = B.Pos + Shift[j];
				const float D = Dist2D(PosA, PosB);
				const float Body = (A.Size + B.Size) * 0.5f;
				float MinD = FMath::Max(PersonalRadius, Body + 3.f);
				const bool bNearShelter = (A.ShelterIndex != INDEX_NONE || B.ShelterIndex != INDEX_NONE
					|| A.State == ELandState::Shelter || B.State == ELandState::Shelter
					|| A.State == ELandState::Forage || B.State == ELandState::Forage);
				if (bNearShelter) MinD = FMath::Max(Body + 0.6f, MinD * 0.88f);
				if (D >= MinD) continue;

				FVector Away = PosA - PosB;
				Away.Z = 0.f;
				if (D < 0.4f) Away = Dir(A.Seed * 13.f + B.Seed * 7.f);
				else Away /= D;
				const float Overlap = MinD - FMath::Max(D, 0.4f);
				const float Push = FMath::Min(Overlap * 0.62f, 3.4f);
				Shift[i] += Away * Push;
				Shift[j] -= Away * Push;
			}
		}
	}

	for (int32 i = 0; i < Animals.Num(); ++i)
	{
		FVector DeltaP = Shift[i];
		DeltaP.Z = 0.f;
		const float Len = DeltaP.Size2D();
		if (Len < 0.05f) continue;
		if (Len > 5.5f) DeltaP *= 5.5f / Len;
		FLandAnimal& A = Animals[i];
		FVector Next = A.Pos + DeltaP;
		if (WalkableCell(Cell(Next)))
		{
			Next.Z = GroundZ(Next);
			A.Pos = Next;
			continue;
		}
		const FVector Slide(DeltaP.X, 0.f, 0.f);
		FVector Try = A.Pos + Slide;
		if (WalkableCell(Cell(Try)))
		{
			Try.Z = GroundZ(Try);
			A.Pos = Try;
			continue;
		}
		Try = A.Pos + FVector(0.f, DeltaP.Y, 0.f);
		if (WalkableCell(Cell(Try)))
		{
			Try.Z = GroundZ(Try);
			A.Pos = Try;
		}
	}
	SeparationSample += float(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0));
}

void ALandWildlifeManager::Walk(FLandAnimal& A, int32 Index, float Dt)
{
	const FLandKind& K = Kinds[A.Kind];
	const ULandMovementProfile& Mv = *K.Move;
	A.StateTime += Dt;
	const bool bMove = A.State == ELandState::Wander || A.State == ELandState::Retreat;
	A.WantSpeed = 0;
	if (A.State == ELandState::Wander) A.WantSpeed = Mv.WalkSpeed;
	if (A.State == ELandState::Retreat) A.WantSpeed = Mv.BurstSpeed;
	if (bMove && Dist2D(A.Pos, A.Target) < 24.f) A.WantSpeed = 0;
	A.Speed = FMath::FInterpConstantTo(A.Speed, A.WantSpeed, Dt, Mv.Acceleration);

	if (bMove && A.Speed > 4.f)
	{
		FVector To = A.Target - A.Pos; To.Z = 0;
		if (!To.IsNearlyZero())
		{
			A.Yaw = YawOf(To);
			ApplySeparation(A, Index);
			// Crabs walk sideways: body faces across the path.
			const float WantFace = A.Yaw + 90.f * (A.Seed > 50.f ? 1.f : -1.f);
			A.Face = FMath::FixedTurn(A.Face, WantFace, Mv.TurnRate * Dt);
			const FVector Prev = A.Pos;
			FVector Next = A.Pos + Dir(A.Yaw) * A.Speed * Dt;
			if (WalkableCell(Cell(Next)))
			{
				Next.Z = GroundZ(Next);
				A.Pos = Next;
				if (bEnableFootprints && !bAnatomicalFootprints && A.Speed > 10.f)
				{
					A.PrintTravel += Dist2D(Prev, A.Pos);
					const float Stride = FootprintStride * (0.86f + 0.28f * FMath::Frac(A.Seed * 3.17f + Clock * 0.07f));
					if (A.PrintTravel >= Stride)
					{
						A.LastPrint = A.Pos;
						StampPrintPair(A);
					}
				}
			}
			else
			{
				PickWander(A);
			}
		}
	}
	else
	{
		A.Pos.Z = GroundZ(A.Pos);
		if (A.State == ELandState::Pause || A.State == ELandState::Shelter)
			A.Face = FMath::FixedTurn(A.Face, A.Face + FMath::Sin(Clock * 1.7f + A.Seed) * 18.f, 40.f * Dt);
	}

	A.Gait = FMath::FInterpTo(A.Gait, A.Speed > 8.f ? 1.f : 0.f, Dt, 6.f);
	A.Forage = FMath::FInterpTo(A.Forage, A.State == ELandState::Forage ? 1.f : 0.f, Dt, 4.f);
	A.Look = FMath::Sin(Clock * 2.1f + A.Seed) * (A.State == ELandState::Pause ? 1.f : 0.25f);
	A.Phase += Dt * Mv.StepRate * (0.35f + A.Gait) * UE_TWO_PI * 0.15f;
	if (bEnableFootprints && bAnatomicalFootprints)
	{
		StampGaitPrints(A);
	}
	else
	{
		A.LastPhase = A.Phase;
	}
	if (A.State == ELandState::Shelter)
	{
		// Keep the crab visible beside the rock, slightly lowered.
		A.Pos.Z = GroundZ(A.Pos) - 2.f;
	}
}

void ALandWildlifeManager::Step(float Dt)
{
	Clock += Dt;
	UpdateDisturbances(Dt);
	const float Interval = 1.f / FMath::Max(DecisionRate, 0.5f);
	DecisionWindow += Dt;
	SeparationSample = 0.f;
	for (int32 i = 0; i < Animals.Num(); ++i)
	{
		FLandAnimal& A = Animals[i];
		if (Asleep(A.Kind)) continue;
		Sense(A, Dt);
		A.ThinkClock -= Dt;
		if (A.ThinkClock <= 0)
		{
			A.ThinkClock += Interval;
			Think(A);
		}
		Walk(A, i, Dt);
	}
	if (bEnableSeparation && bImprovedSeparation)
	{
		ResolvePersonalSpace();
	}
	if (bEnableSeparation)
	{
		Stats.SeparationMs = FMath::Lerp(Stats.SeparationMs, SeparationSample, 0.08f);
	}
	else
	{
		Stats.SeparationMs = 0.f;
	}
	if (DecisionWindow >= 1.f)
	{
		Stats.DecisionsPerSecond = Decisions / DecisionWindow;
		Decisions = 0;
		DecisionWindow = 0;
	}
}

void ALandWildlifeManager::Upload()
{
	for (const FLandAnimal& A : Animals)
	{
		FLandBatch& B = Batches[A.Batch];
		const float S = FMath::Max(A.Size / 32.f, 0.001f);
		B.Transforms[A.Slot] = FTransform(FRotator(0, A.Face, 0), A.Pos, FVector(S));
		float* D = &B.Data[A.Slot * NumData];
		D[0] = A.Phase; D[1] = A.Gait; D[2] = A.Forage; D[3] = A.Look;
	}
	for (int32 b = 0; b < Batches.Num(); ++b)
	{
		Components[b]->SetCustomData(0, Batches[b].Transforms.Num() - 1, Batches[b].Data, false);
		Components[b]->BatchUpdateInstancesTransforms(0, Batches[b].Transforms, true, false, true);
	}
}

void ALandWildlifeManager::ClearFootprints()
{
	if (FootprintComponent)
	{
		FootprintComponent->DestroyComponent();
		FootprintComponent = nullptr;
	}
	FootprintMid = nullptr;
	Prints.Reset();
	PrintHead = 0;
	LivePrints = 0;
}

void ALandWildlifeManager::PrepareFootprints()
{
	ClearFootprints();
	if (!bEnableFootprints || !FootprintMesh || !FootprintMaterial || MaxFootprints <= 0) return;

	FootprintMid = UMaterialInstanceDynamic::Create(FootprintMaterial, this);
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
	C->SetMobility(EComponentMobility::Movable);
	C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(FootprintMesh);
	C->SetMaterial(0, FootprintMid ? FootprintMid.Get() : FootprintMaterial.Get());
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetGenerateOverlapEvents(false);
	C->SetCastShadow(false);
	C->bAffectDynamicIndirectLighting = false;
	C->SetCullDistances(0, 4500);
	C->NumCustomDataFloats = 3;
	C->RegisterComponent();
	FootprintComponent = C;

	Prints.SetNum(MaxFootprints);
	TArray<FTransform> Hidden;
	Hidden.Init(FTransform(FRotator::ZeroRotator, FVector::ZeroVector, FVector::ZeroVector), MaxFootprints);
	C->AddInstances(Hidden, false, true, false);
}

bool ALandWildlifeManager::CanPrint(const FVector& P) const
{
	const int32 C = Cell(P);
	if (!WalkableCell(C) || !SlopeZ.IsValidIndex(C)) return false;
	const float Above = Height[C] - Water;
	if (Above < 6.f || Above > FootprintSandMaxHeight) return false;
	if (SlopeZ[C] < 0.92f) return false;
	return true;
}

void ALandWildlifeManager::StampPrint(const FVector& P, float Yaw, float Scale, float Life, float YawJitter, float ScaleX, float ScaleY)
{
	if (!FootprintComponent || Prints.IsEmpty()) return;
	FLandPrint& Slot = Prints[PrintHead];
	if (Slot.bLive) --LivePrints;
	Slot.Pos = FVector(P.X, P.Y, GroundZ(P) + 0.35f);
	Slot.Yaw = Yaw + Rng.FRandRange(-YawJitter, YawJitter);
	Slot.Spawn = Clock;
	Slot.Life = Life;
	Slot.Scale = Scale;
	Slot.bLive = true;
	++LivePrints;
	const FTransform Xf(FRotator(0.f, Slot.Yaw, 0.f), Slot.Pos, FVector(Slot.Scale * ScaleX, Slot.Scale * ScaleY, 1.f));
	FootprintComponent->UpdateInstanceTransform(PrintHead, Xf, true, true, true);
	FootprintComponent->SetCustomDataValue(PrintHead, 0, Slot.Spawn, false);
	FootprintComponent->SetCustomDataValue(PrintHead, 1, Slot.Life, false);
	FootprintComponent->SetCustomDataValue(PrintHead, 2, Slot.Scale, true);
	PrintHead = (PrintHead + 1) % Prints.Num();
}

void ALandWildlifeManager::StampPrintPair(FLandAnimal& A)
{
	if (!FootprintComponent || Prints.IsEmpty()) return;

	const FVector Fwd = Dir(A.Yaw);
	const FVector Side = Dir(A.Yaw + 90.f);
	const float Half0 = A.Size * (0.26f + 0.04f * FMath::Frac(A.Seed * 1.9f));
	const float Scale = 0.86f + 0.22f * FMath::Frac(A.Seed * 2.3f + Clock);
	const float Stagger0 = 2.6f + 1.8f * FMath::Frac(A.Seed * 4.1f + float(A.PrintStep) * 0.37f);
	const float Lead = (A.PrintStep & 1) ? 1.f : -1.f;
	const float YawJitter = 8.f * (FMath::Frac(A.Seed) - 0.5f);

	FVector Left = FVector::ZeroVector;
	FVector Right = FVector::ZeroVector;
	bool bReady = false;
	bool bNudged = false;
	for (int32 i = 0; i < 5; ++i)
	{
		const float Half = Half0 * (1.f - 0.16f * float(i));
		const float Stagger = Stagger0 * (1.f - 0.18f * float(i));
		Left = A.Pos + Side * Half + Fwd * (Stagger * Lead);
		Right = A.Pos - Side * Half - Fwd * (Stagger * Lead);
		if (CanPrint(Left) && CanPrint(Right))
		{
			bReady = true;
			bNudged = i > 0;
			break;
		}
	}

	if (!bReady)
	{
		++PairSkips;
		A.PrintTravel = FMath::Max(0.f, A.PrintTravel - 5.f);
		return;
	}

	A.PrintTravel = 0.f;
	++A.PrintStep;
	if (bNudged) ++PairNudges;
	const float Life = FootprintLife * Rng.FRandRange(0.82f, 1.18f);
	StampPrint(Left, A.Yaw, Scale, Life);
	StampPrint(Right, A.Yaw + YawJitter, Scale * 0.94f, Life);
	++PairStamps;
}

void ALandWildlifeManager::StampGaitPrints(FLandAnimal& A)
{
	const uint64 T0 = FPlatformTime::Cycles64();
	const bool bMoving = (A.State == ELandState::Wander || A.State == ELandState::Retreat)
		&& A.Speed > 10.f && A.Gait > 0.38f;
	if (!bMoving || !FootprintComponent || Prints.IsEmpty())
	{
		A.LastPhase = A.Phase;
		FootprintSample += float(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0));
		return;
	}

	const float Body = FMath::Max(A.Size / 32.f, 0.001f);
	const FRotator FaceRot(0.f, A.Face, 0.f);
	static const float LegX[4] = { -4.5f, -0.5f, 3.5f, 7.5f };
	int32 Planted = 0;
	for (int32 SideIndex = 0; SideIndex < 2; ++SideIndex)
	{
		const float Side = SideIndex == 0 ? -1.f : 1.f;
		for (int32 Leg = 0; Leg < 4; ++Leg)
		{
			const float PhaseOff = FMath::Frac(float(Leg) * 0.25f + (Side > 0.f ? 0.5f : 0.f));
			const float Offset = PhaseOff * UE_TWO_PI;
			const float Prev = A.LastPhase + Offset - UE_PI;
			const float Curr = A.Phase + Offset - UE_PI;
			if (FMath::FloorToInt(Curr / UE_TWO_PI) <= FMath::FloorToInt(Prev / UE_TWO_PI)) continue;

			const float JitterX = 0.35f * (FMath::Frac(A.Seed * 2.7f + float(Leg) * 1.3f + Clock * 0.11f) - 0.5f);
			const float JitterY = 0.45f * (FMath::Frac(A.Seed * 4.1f + float(Leg) * 0.7f + Side) - 0.5f);
			const FVector Local((LegX[Leg] + JitterX) * Body, (15.5f * Side + JitterY) * Body, 0.f);
			FVector Foot = A.Pos + FaceRot.RotateVector(Local);
			if (!CanPrint(Foot))
			{
				Foot = A.Pos + FaceRot.RotateVector(FVector(LegX[Leg] * Body, 12.4f * Side * Body, 0.f));
				if (!CanPrint(Foot)) continue;
			}
			const float Scale = 0.34f + 0.08f * FMath::Frac(A.Seed * 1.9f + float(Leg) * 0.37f + Clock * 0.05f);
			const float Life = FootprintLife * Rng.FRandRange(0.84f, 1.12f);
			StampPrint(Foot, A.Face + 90.f * Side, Scale, Life, 5.5f, 1.02f, 0.78f);
			++Planted;
		}
	}
	if (Planted > 0)
	{
		GaitStamps += Planted;
		A.LastPrint = A.Pos;
		++A.PrintStep;
	}
	A.LastPhase = A.Phase;
	FootprintSample += float(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0));
}

void ALandWildlifeManager::UpdateFootprints(float Dt)
{
	if (!FootprintComponent) return;
	if (FootprintMid) FootprintMid->SetScalarParameterValue(TEXT("PrintTime"), Clock);
	PrintClock -= Dt;
	if (PrintClock > 0.f) return;
	PrintClock = 0.12f;
	LivePrints = 0;
	for (int32 i = 0; i < Prints.Num(); ++i)
	{
		FLandPrint& Slot = Prints[i];
		if (!Slot.bLive) continue;
		if (Clock - Slot.Spawn >= Slot.Life)
		{
			Slot.bLive = false;
			FootprintComponent->UpdateInstanceTransform(i, FTransform(FRotator::ZeroRotator, Slot.Pos, FVector::ZeroVector), true, false, true);
			continue;
		}
		++LivePrints;
	}
	FootprintComponent->MarkRenderStateDirty();
}
