#include "AquaticLifeManager.h"

#include "BuoyancyComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Modules/ModuleManager.h"
#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, AquaticLife)
DEFINE_LOG_CATEGORY_STATIC(LogAquaticLife, Log, All);

namespace AquaticImpl
{
	constexpr int32 NumData = 5;   // phase, swing, bend, gape, gulp
	constexpr float MinGap = 20.f;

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
	bool Alive(const FAquaticFish& F) { return F.State != EAquaticState::Eaten && F.State != EAquaticState::Gone; }
	bool Afraid(const FAquaticSwimmer& S) { return S.State == EAquaticState::Flee || S.State == EAquaticState::Hide; }
}
using namespace AquaticImpl;

bool UAquaticEnvironment::SetGrid(FVector2D InOrigin, float InCellSize, int32 InSizeX, int32 InSizeY, float InWaterLevel,
	const TArray<float>& InFloor, const TArray<float>& InCover, const TArray<uint8>& InCoral,
	const TArray<uint8>& InWeed, const TArray<uint8>& InRock, const TArray<FAquaticFeature>& InFeatures)
{
	const int32 N = InSizeX * InSizeY;
	if (N <= 0 || InFloor.Num() != N || InCover.Num() != N || InCoral.Num() != N || InWeed.Num() != N || InRock.Num() != N)
	{
		return false;
	}
	Modify();
	Origin = InOrigin; CellSize = InCellSize; SizeX = InSizeX; SizeY = InSizeY; WaterLevel = InWaterLevel;
	Floor = InFloor; Cover = InCover; Coral = InCoral; Weed = InWeed; Rock = InRock; Features = InFeatures;
	return true;
}

bool UAquaticEnvironment::IsUsable() const
{
	const int32 N = SizeX * SizeY;
	return SizeX > 1 && SizeY > 1 && Floor.Num() == N && Cover.Num() == N && Coral.Num() == N && Weed.Num() == N && Rock.Num() == N;
}

AAquaticLifeManager::AAquaticLifeManager()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAquaticLifeManager::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (GetWorld() && GetWorld()->WorldType == EWorldType::Editor && Environment)
	{
		Rebuild();
	}
}

void AAquaticLifeManager::BeginPlay()
{
	Super::BeginPlay();
	Rebuild();
}

void AAquaticLifeManager::EndPlay(const EEndPlayReason::Type Reason)
{
	ReleaseActor();
	Super::EndPlay(Reason);
}

void AAquaticLifeManager::Clear()
{
	for (UInstancedStaticMeshComponent* C : Components)
	{
		if (C) C->DestroyComponent();
	}
	Components.Reset(); Navs.Reset(); Kinds.Reset(); Fish.Reset(); Schools.Reset(); Batches.Reset();
	Individuals.Reset(); Predators.Reset(); Sleeping.Reset();
	Boats.RemoveAll([](const FAquaticDisturbance& B) { return !B.bVirtual; });
	Stats = FAquaticStats();
	Clock = 0; LastHunt = -1000; ActiveHunts = 0; Decisions = 0; DecisionWindow = 0; SleepClock = 0;
}

// ------------------------------------------------------------------ setup

bool AAquaticLifeManager::Prepare()
{
	if (!Population || Population->Placements.IsEmpty()) return false;
	UWorld* World = GetWorld();
	const FVector Probe = Population->Placements[0].Center;

	Env = Environment;
	bool bHaveWater = false;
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
				bHaveWater = true;
				break;
			}
		}
	}

	if (!Env || !Env->IsUsable())
	{
		// No baked data: sample solid ground under the placements.
		FBox2D Box(ForceInit);
		for (const FAquaticPlacement& P : Population->Placements)
		{
			const float R = (P.Radius > 0 ? P.Radius : 1000.f) * 1.6f;
			Box += FVector2D(P.Center) - R;
			Box += FVector2D(P.Center) + R;
		}
		Env = NewObject<UAquaticEnvironment>(this);
		if (!bHaveWater) Water = GetActorLocation().Z;
		Env->WaterLevel = Water;
		Env->CellSize = FMath::Max(100.f, float(Box.GetSize().GetMax()) / 160.f);
		Env->Origin = Box.Min;
		Env->SizeX = FMath::CeilToInt(Box.GetSize().X / Env->CellSize) + 1;
		Env->SizeY = FMath::CeilToInt(Box.GetSize().Y / Env->CellSize) + 1;
		const int32 N = Env->SizeX * Env->SizeY;
		Env->Floor.SetNum(N);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AquaticBake), true, this);
		for (TActorIterator<AWaterBody> It(World); It; ++It) Params.AddIgnoredActor(*It);
		for (int32 i = 0; i < N; ++i)
		{
			FVector C = CellCenter(i);
			FHitResult Hit;
			const bool bHit = World->LineTraceSingleByObjectType(Hit, FVector(C.X, C.Y, Water + 500), FVector(C.X, C.Y, Water - 10000),
				FCollisionObjectQueryParams(ECC_WorldStatic), Params);
			Env->Floor[i] = bHit ? Hit.ImpactPoint.Z : Water - 10000;
		}
		Env->Cover = Env->Floor;
		Env->Coral.SetNumZeroed(N); Env->Weed.SetNumZeroed(N); Env->Rock.SetNumZeroed(N);
	}
	if (!bHaveWater) Water = Env->WaterLevel;
	Stats.WaterLevel = Water;
	return true;
}

int32 AAquaticLifeManager::Cell(const FVector& P) const
{
	const int32 X = FMath::RoundToInt((P.X - Env->Origin.X) / Env->CellSize);
	const int32 Y = FMath::RoundToInt((P.Y - Env->Origin.Y) / Env->CellSize);
	return (X < 0 || Y < 0 || X >= Env->SizeX || Y >= Env->SizeY) ? INDEX_NONE : Y * Env->SizeX + X;
}

FVector AAquaticLifeManager::CellCenter(int32 C) const
{
	return FVector(Env->Origin.X + (C % Env->SizeX) * Env->CellSize, Env->Origin.Y + (C / Env->SizeX) * Env->CellSize, 0);
}

int32 AAquaticLifeManager::NavFor(const FAquaticKind& K)
{
	const float Len = K.Species->Length * (1 + K.Species->SizeVariation);
	const float HalfH = Len * K.Species->HalfHeight;
	const float High = Water - K.Move->SurfaceClearance - HalfH;
	for (int32 i = 0; i < Navs.Num(); ++i)
	{
		if (FMath::IsNearlyEqual(Navs[i].HalfLength, Len * 0.5f) && FMath::IsNearlyEqual(Navs[i].High, High) && FMath::IsNearlyEqual(Navs[i].Margin, K.Move->FloorClearance + HalfH)) return i;
	}
	FAquaticNav& N = Navs.AddDefaulted_GetRef();
	N.High = High; N.HalfLength = Len * 0.5f; N.Margin = K.Move->FloorClearance + HalfH;
	const int32 SX = Env->SizeX, SY = Env->SizeY, Count = SX * SY;
	const float Cs = Env->CellSize;
	// One extra cell keeps bilinear samples above the true requirement.
	const float Reach = FMath::Max(Cs, Len * 0.45f) + Cs * 0.75f;
	const int32 R = FMath::CeilToInt(Reach / Cs);
	TArray<FIntPoint> Disc;
	for (int32 y = -R; y <= R; ++y)
		for (int32 x = -R; x <= R; ++x)
			if ((x * x + y * y) * Cs * Cs <= Reach * Reach) Disc.Add({ x, y });

	N.Low.SetNumUninitialized(Count);
	N.Region.Init(-1, Count);
	for (int32 y = 0; y < SY; ++y)
	{
		for (int32 x = 0; x < SX; ++x)
		{
			float Top = -UE_BIG_NUMBER;
			for (const FIntPoint& D : Disc)
			{
				const int32 i = FMath::Clamp(y + D.Y, 0, SY - 1) * SX + FMath::Clamp(x + D.X, 0, SX - 1);
				Top = FMath::Max3(Top, Env->Floor[i], Env->Cover[i]);
			}
			const int32 c = y * SX + x;
			N.Low[c] = Top + K.Move->FloorClearance + HalfH;
			if (N.Low[c] < High - MinGap && x > 0 && y > 0 && x < SX - 1 && y < SY - 1) N.Region[c] = 0;
		}
	}
	// Gentle ramps up to obstacles so fish climb instead of popping.
	const float Drop = Cs * 0.7f;
	auto Relax = [&](int32 c, int32 n)
	{
		if (N.Region[c] == 0 && N.Region[n] == 0) N.Low[c] = FMath::Max(N.Low[c], N.Low[n] - Drop);
	};
	for (int32 y = 1; y < SY - 1; ++y)
		for (int32 x = 1; x < SX - 1; ++x) { const int32 c = y * SX + x; Relax(c, c - 1); Relax(c, c - SX); }
	for (int32 y = SY - 2; y > 0; --y)
		for (int32 x = SX - 2; x > 0; --x) { const int32 c = y * SX + x; Relax(c, c + 1); Relax(c, c + SX); }

	// Drop one-cell slivers where a fish would wedge.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		TArray<int32> Kept = N.Region;
		for (int32 c = SX; c < Count - SX; ++c)
			if (N.Region[c] == 0 && (N.Region[c - 1] == 0) + (N.Region[c + 1] == 0) + (N.Region[c - SX] == 0) + (N.Region[c + SX] == 0) < 3) Kept[c] = -1;
		N.Region = MoveTemp(Kept);
	}
	// Blocked cells borrow a neighbour's height so edges interpolate smoothly.
	TArray<float> Filled = N.Low;
	for (int32 y = 1; y < SY - 1; ++y)
		for (int32 x = 1; x < SX - 1; ++x)
		{
			const int32 c = y * SX + x;
			if (N.Region[c] == 0) continue;
			float Best = -UE_BIG_NUMBER;
			for (int32 j = -1; j <= 1; ++j)
				for (int32 i = -1; i <= 1; ++i)
					if (N.Region[c + j * SX + i] == 0) Best = FMath::Max(Best, N.Low[c + j * SX + i]);
			Filled[c] = Best > -UE_BIG_NUMBER ? Best : High;
		}
	N.Low = MoveTemp(Filled);

	int32 Next = 1;
	TArray<int32> Stack;
	for (int32 c = 0; c < Count; ++c)
	{
		if (N.Region[c] != 0) continue;
		N.Region[c] = Next;
		Stack.Add(c);
		while (Stack.Num())
		{
			const int32 a = Stack.Pop(EAllowShrinking::No);
			for (int32 b : { a - 1, a + 1, a - SX, a + SX })
				if (N.Region[b] == 0) { N.Region[b] = Next; Stack.Add(b); }
		}
		++Next;
	}
	return Navs.Num() - 1;
}

float AAquaticLifeManager::LowAt(const FAquaticNav& N, const FVector& P) const
{
	const float FX = FMath::Clamp(float((P.X - Env->Origin.X) / Env->CellSize), 0.f, Env->SizeX - 1.001f);
	const float FY = FMath::Clamp(float((P.Y - Env->Origin.Y) / Env->CellSize), 0.f, Env->SizeY - 1.001f);
	const int32 X = int32(FX), Y = int32(FY), c = Y * Env->SizeX + X;
	return FMath::Lerp(FMath::Lerp(N.Low[c], N.Low[c + 1], FX - X), FMath::Lerp(N.Low[c + Env->SizeX], N.Low[c + Env->SizeX + 1], FX - X), FY - Y);
}

bool AAquaticLifeManager::Open(const FAquaticKind& K, const FVector& P) const
{
	const int32 c = Cell(P);
	return c != INDEX_NONE && Navs[K.Nav].Region[c] == K.Region;
}

bool AAquaticLifeManager::PathClear(const FAquaticKind& K, const FVector& A, const FVector& B) const
{
	const int32 Steps = FMath::Max(1, FMath::CeilToInt(Dist2D(A, B) / (Env->CellSize * 0.5f)));
	for (int32 i = 1; i <= Steps; ++i)
		if (!Open(K, FMath::Lerp(A, B, float(i) / Steps))) return false;
	return true;
}

bool AAquaticLifeManager::NearestOpen(const FAquaticKind& K, FVector& P, float Reach) const
{
	if (Open(K, P)) return true;
	for (float r = Env->CellSize; r <= Reach; r += Env->CellSize)
		for (int32 i = 0; i < 16; ++i)
		{
			const FVector Q = P + Dir(i * 22.5f) * r;
			if (Open(K, Q)) { P = Q; return true; }
		}
	return false;
}

float AAquaticLifeManager::GetFloorHeight(FVector Location) const
{
	if (!Env) return 0;
	const int32 c = Cell(Location);
	return c == INDEX_NONE ? Water : FMath::Max(Env->Floor[c], Env->Cover[c]);
}

float AAquaticLifeManager::Score(const FAquaticKind& K, const FVector& P) const
{
	const int32 c = Cell(P);
	if (c == INDEX_NONE) return 0;
	const float Depth = Water - Env->Floor[c];
	const float Co = Env->Coral[c] / 255.f, We = Env->Weed[c] / 255.f, Ro = Env->Rock[c] / 255.f;
	const UAquaticHabitatDefinition& H = *K.Home;
	float S = 0.05f + Co * H.CoralAffinity + We * H.WeedAffinity + Ro * H.RockAffinity + (1 - FMath::Max3(Co, We, Ro)) * H.OpenAffinity;
	const float Off = FMath::Max3(0.f, float(H.DepthRange.X) - Depth, Depth - float(H.DepthRange.Y));
	return S * FMath::Exp(-Off / 100.f);
}

float AAquaticLifeManager::PreferredZ(const FAquaticSwimmer& S, const FVector& P, float Bias)
{
	const FAquaticKind& K = Kinds[S.Kind];
	const FAquaticNav& N = Navs[K.Nav];
	const float Lo = LowAt(N, P);
	// In deep water keep fish within the habitat's depth range.
	const float Bottom = FMath::Max(Lo, FMath::Min(N.High - 100.f, Water - float(K.Home->DepthRange.Y)));
	const float T = FMath::Clamp(K.Move->DepthPreference + Bias, 0.f, 1.f);
	return FMath::Clamp(FMath::Lerp(N.High, Bottom, T), Lo, N.High);
}

void AAquaticLifeManager::Rebuild(float PopulationScale)
{
	Clear();
	if (!Prepare()) return;
	Rng.Initialize(Population->Seed);
	TMap<TPair<const UStaticMesh*, const UMaterialInterface*>, int32> BatchOf;

	auto BatchFor = [&](const UAquaticSpecies* Sp, int32 Variant)
	{
		UMaterialInterface* M = Sp->Variants.IsValidIndex(Variant) ? Sp->Variants[Variant].Get() : nullptr;
		const TPair<const UStaticMesh*, const UMaterialInterface*> Key(Sp->Mesh.Get(), M);
		if (int32* Found = BatchOf.Find(Key)) return *Found;
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetMobility(EComponentMobility::Movable);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(RootComponent);
		C->SetStaticMesh(Sp->Mesh);
		if (M) C->SetMaterial(0, M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(Sp->bCastShadow);
		C->bAffectDynamicIndirectLighting = false;
		C->bAffectDistanceFieldLighting = false;
		C->bVisibleInRayTracing = false;
		C->SetReceivesDecals(false);
		C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
		C->SetWorldPositionOffsetDisableDistance(5000);
		C->SetCullDistances(0, int32(Sp->CullDistance));
		C->NumCustomDataFloats = NumData;
		C->RegisterComponent();
		Components.Add(C);
		Batches.AddDefaulted();
		BatchOf.Add(Key, Batches.Num() - 1);
		return Batches.Num() - 1;
	};

	for (const FAquaticPlacement& P : Population->Placements)
	{
		const UAquaticSpecies* Sp = P.Species;
		if (!Sp || !Sp->Mesh || P.Count <= 0) continue;
		FAquaticKind K;
		K.Species = Sp;
		K.Move = P.Movement ? P.Movement.Get() : Sp->Movement.Get();
		K.Mind = P.Behaviour ? P.Behaviour.Get() : Sp->Behaviour.Get();
		K.Home = P.Habitat ? P.Habitat.Get() : Sp->Habitat.Get();
		if (!K.Move || !K.Mind || !K.Home)
		{
			UE_LOG(LogAquaticLife, Warning, TEXT("%s is missing a profile"), *Sp->GetName());
			continue;
		}
		K.Nav = NavFor(K);
		K.Label = P.Label;
		K.Radius = P.Radius > 0 ? P.Radius : K.Home->DefaultRadius;

		// Home in the largest nearby body of water.
		const FAquaticNav& N = Navs[K.Nav];
		TMap<int32, int32> Votes;
		for (int32 i = 0; i < 64; ++i)
		{
			const int32 c = Cell(P.Center + Dir(i * 137.5f) * K.Radius * FMath::Sqrt((i + 0.5f) / 64.f));
			if (c != INDEX_NONE && N.Region[c] > 0) Votes.FindOrAdd(N.Region[c])++;
		}
		int32 Best = 0;
		for (const auto& V : Votes) if (V.Value > Best) { Best = V.Value; K.Region = V.Key; }
		FVector Home = P.Center;
		if (K.Region < 0 || !NearestOpen(K, Home, K.Radius))
		{
			UE_LOG(LogAquaticLife, Warning, TEXT("No swimmable water for %s"), *P.Label.ToString());
			continue;
		}
		K.Center = FVector2D(Home);
		for (int32 i = 0; i < Env->Features.Num(); ++i)
			if (FVector2D::Distance(K.Center, FVector2D(Env->Features[i].Location)) < K.Radius + FMath::Max(K.Mind->ShelterRange, 300.f))
				K.Features.Add(i);
		const int32 KindIndex = Kinds.Add(MoveTemp(K));
		const FAquaticKind& Kind = Kinds[KindIndex];
		const int32 Count = FMath::Max(1, FMath::RoundToInt(P.Count * PopulationScale));
		auto PickVariant = [&]() { return P.Variant >= 0 ? P.Variant : (Sp->Variants.Num() ? Rng.RandHelper(Sp->Variants.Num()) : -1); };

		auto Init = [&](FAquaticSwimmer& S)
		{
			S.Kind = KindIndex;
			S.Pos = Home;
			S.Yaw = S.SteerYaw = Rng.FRandRange(-180, 180);
			S.Seed = Rng.FRandRange(0, 100);
			S.Speed = S.WantSpeed = Kind.Move->CruiseSpeed;
			S.ThinkClock = Rng.FRand() / DecisionRate;
			S.SteerClock = Rng.FRand() * 0.1f;
			S.Side = Rng.FRand() < 0.5f ? -1.f : 1.f;
		};
		auto AddFish = [&](int32 Variant) -> FAquaticFish&
		{
			FAquaticFish& F = Fish.AddDefaulted_GetRef();
			Init(F);
			F.Length = Sp->Length * Rng.FRandRange(1 - Sp->SizeVariation, 1 + Sp->SizeVariation);
			F.Phase = Rng.FRandRange(0, UE_TWO_PI);
			F.Batch = BatchFor(Sp, Variant);
			FAquaticBatch& B = Batches[F.Batch];
			F.Slot = B.Transforms.Add(FTransform::Identity);
			B.Data.AddZeroed(NumData);
			return F;
		};

		if (Kind.Mind->bSchools)
		{
			// Extra population becomes extra schools of the authored size.
			const int32 NumSchools = FMath::Max(1, FMath::RoundToInt(PopulationScale));
			const int32 Per = FMath::Max(1, Count / NumSchools);
			for (int32 s = 0; s < NumSchools; ++s)
			{
				const int32 SchoolIndex = Schools.Num();
				FAquaticSchool& Sc = Schools.AddDefaulted_GetRef();
				const int32 Groups = FMath::Clamp(Kind.Mind->Subgroups, 1, FMath::Max(1, Per / 6));
				Sc.Leaders.SetNum(Groups);
				Init(Sc.Leaders[0]);
				if (s > 0 && PickWander(Sc.Leaders[0])) Sc.Leaders[0].Pos = Sc.Leaders[0].Target;
				Sc.Leaders[0].Pos.Z = PreferredZ(Sc.Leaders[0], Sc.Leaders[0].Pos);
				Sc.Leaders[0].Progress = Sc.Leaders[0].Pos;
				PickWander(Sc.Leaders[0]);
				Sc.Leaders[0].Yaw = YawOf(Sc.Leaders[0].Target - Sc.Leaders[0].Pos);
				for (int32 g = 1; g < Groups; ++g)
				{
					Sc.Leaders[g] = Sc.Leaders[0];
					Sc.Leaders[g].Seed += g * 17.f;
				}
				Sc.FrameYaw.Init(Sc.Leaders[0].Yaw, Groups);
				Sc.SplitClock = Rand(Kind.Mind->SplitInterval);
				const float Gap = Kind.Mind->Spacing;
				Sc.Extent = Gap * FMath::Pow(float(Per), 0.36f) * 0.62f;
				const int32 Variant = PickVariant();
				TArray<FVector> Slots;
				for (int32 i = 0; i < Per; ++i)
				{
					FVector O;
					for (int32 Try = 0; Try < 30; ++Try)
					{
						const FVector U = Rng.VRand() * FMath::Pow(Rng.FRand(), 0.4f);
						O = U * FVector(1.6f, 1.0f, 0.45f) * Sc.Extent * (1 + Try * 0.015f);
						bool bFree = true;
						for (const FVector& Q : Slots) if (FVector::DistSquared(O, Q) < Gap * Gap * 0.7f) { bFree = false; break; }
						if (bFree) break;
					}
					Slots.Add(O);
					const int32 Index = Fish.Num();
					FAquaticFish& F = AddFish(Variant);
					F.School = SchoolIndex;
					F.Offset = O;
					F.Lag = Rng.FRandRange(0.8f, 1.5f);
					// Split across the width so subgroups peel off sideways.
					F.Group = FMath::Clamp(int32((O.Y / (Sc.Extent * 1.6f) + 0.5f) * Groups), 0, Groups - 1);
					Sc.Members.Add(Index);
					PlaceMember(Sc, F);
				}
				for (int32 i = 0; i < Per; ++i)
				{
					float D = UE_BIG_NUMBER;
					for (int32 j = 0; j < Per; ++j)
					{
						const float d = FVector::DistSquared(Slots[i], Slots[j]);
						if (i != j && d < D) { D = d; Fish[Sc.Members[i]].Neighbour = Sc.Members[j]; }
					}
				}
				Stats.SchoolFish += Per;
			}
		}
		else
		{
			for (int32 i = 0; i < Count; ++i)
			{
				const int32 Index = Fish.Num();
				FAquaticFish& F = AddFish(PickVariant());
				for (int32 Try = 0; Try < 6; ++Try)
				{
					if (!PickWander(F)) break;
					F.Pos = F.Target;
					bool bFree = true;
					for (int32 o : Individuals) if (FVector::Dist(Fish[o].Pos, F.Pos) < F.Length * 2) { bFree = false; break; }
					if (bFree) break;
				}
				F.Pos.Z = PreferredZ(F, F.Pos);
				F.Progress = F.Pos;
				PickWander(F);
				F.Yaw = YawOf(F.Target - F.Pos);
				F.HuntClock = Rand(Kind.Mind->HuntInterval) * Rng.FRandRange(0.3f, 0.8f);
				Individuals.Add(Index);
				if (Kind.Mind->bHunts) Predators.Add(Index);
				++Stats.Individuals;
			}
		}
	}
	Stats.Schools = Schools.Num();
	Stats.Batches = Batches.Num();
	Sleeping.Init(false, Kinds.Num());
	for (int32 b = 0; b < Batches.Num(); ++b) Components[b]->AddInstances(Batches[b].Transforms, false, true, false);

	if (GetWorld()->IsGameWorld())
	{
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if ((bAvoidBuoyantActors && It->FindComponentByClass<UBuoyancyComponent>()) || (!BoatTag.IsNone() && It->ActorHasTag(BoatTag)))
			{
				FVector O, E;
				It->GetActorBounds(true, O, E);
				AddDisturbance(*It, FMath::Clamp(float(FMath::Max(E.X, E.Y)) * 0.6f, 80.f, 1500.f));
			}
		}
	}
	Upload();
}

void AAquaticLifeManager::AddDisturbance(AActor* Actor, float Radius)
{
	if (!Actor || Boats.ContainsByPredicate([Actor](const FAquaticDisturbance& B) { return B.Actor == Actor; })) return;
	FAquaticDisturbance& B = Boats.AddDefaulted_GetRef();
	B.Actor = Actor; B.Pos = Actor->GetActorLocation(); B.Radius = Radius;
}

void AAquaticLifeManager::RemoveDisturbance(AActor* Actor)
{
	Boats.RemoveAll([Actor](const FAquaticDisturbance& B) { return !B.bVirtual && B.Actor == Actor; });
}

// ------------------------------------------------------------------ frame

void AAquaticLifeManager::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bPaused || Fish.IsEmpty()) return;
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
	const double T0 = FPlatformTime::Seconds();
	Step(FMath::Min(Dt, 0.1f));
	const double T1 = FPlatformTime::Seconds();
	Upload();
	const double T2 = FPlatformTime::Seconds();
	Stats.SimulationMs = FMath::Lerp(Stats.SimulationMs, float((T1 - T0) * 1000), 0.05f);
	Stats.UploadMs = FMath::Lerp(Stats.UploadMs, float((T2 - T1) * 1000), 0.05f);
}

void AAquaticLifeManager::Advance(float Seconds)
{
	TGuardValue<bool> Guard(bTesting, true);
	for (float t = 0; t < Seconds; t += 1 / 30.f) { MoveDriven(1 / 30.f); Step(1 / 30.f); }
	Upload();
}

// The review driver moves in step with the simulation, also while advancing.
void AAquaticLifeManager::MoveDriven(float Dt)
{
	AActor* A = Driven.Get();
	if (!A) return;
	FVector P = A->GetActorLocation();
	FVector To = DriveTo - P; To.Z = 0;
	if (To.Size() <= DriveVel.Size() * Dt) DriveVel = FVector::ZeroVector;
	P += DriveVel * Dt;
	A->SetActorLocationAndRotation(P, DriveVel.IsZero() ? A->GetActorRotation() : DriveVel.Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
	for (FAquaticDisturbance& B : Boats) if (B.Actor == A) { B.Pos = P; B.Vel = DriveVel; }
}

void AAquaticLifeManager::UpdateBoats(float Dt)
{
	for (int32 i = Boats.Num() - 1; i >= 0; --i)
	{
		FAquaticDisturbance& B = Boats[i];
		if (B.bVirtual) { B.Pos += B.Vel * Dt; continue; }
		AActor* A = B.Actor.Get();
		if (!A) { Boats.RemoveAt(i); continue; }
		if (bTesting || A == Driven.Get()) continue;
		const FVector P = A->GetActorLocation();
		FVector V = (P - B.Pos) / FMath::Max(Dt, 1e-4f);
		V.Z = 0;
		if (V.Size() > 5000) V = FVector::ZeroVector;   // teleported
		B.Vel = FMath::Lerp(B.Vel, V, Ease(6.f, Dt));
		B.Pos = P;
	}
}

void AAquaticLifeManager::Step(float Dt)
{
	Clock += Dt;
	UpdateBoats(Dt);
	for (int32 i : Individuals)
	{
		FAquaticFish& F = Fish[i];
		if (Asleep(F.Kind) && !bTesting && F.State != EAquaticState::Hunt && F.State != EAquaticState::Eaten) continue;
		F.StateTime += Dt;
		if (F.State == EAquaticState::Gone)
		{
			if (Population->RespawnDelay > 0 && F.StateTime > Population->RespawnDelay) Respawn(F);
			continue;
		}
		if (F.State == EAquaticState::Eaten)
		{
			if (FAquaticFish* E = Resolve(F.EatenBy)) F.Pos = FMath::Lerp(F.Pos, Mouth(*E) - Dir(E->Yaw) * E->Length * 0.12f, Ease(18.f, Dt));
			F.Visible = FMath::Max(0.f, 1 - FMath::Square(F.StateTime / 0.3f));
			if (F.Visible <= 0) { Enter(F, EAquaticState::Gone, 0); F.EatenBy.Reset(); }
			continue;
		}
		F.Visible = FMath::Min(1.f, F.Visible + Dt * 0.7f);
		F.ThinkClock -= Dt;
		if (F.ThinkClock <= 0)
		{
			const float Interval = 1.f / FMath::Max(DecisionRate, 0.5f);
			F.ThinkClock += Interval;
			Think(F, Interval, i);
		}
		if (F.State == EAquaticState::Hunt) UpdateHunt(i, Dt);
		if (F.State == EAquaticState::Feed)
		{
			const float T = F.StateTime / FMath::Max(F.StateLimit, 0.1f);
			F.Gape = FMath::Max(0.f, F.Gape - (F.StateTime > 0.15f ? Dt * 6.f : 0.f));
			// A second small chomp, then the swallow travels down the body.
			if (T > 0.2f && T < 0.4f) F.Gape = FMath::Sin((T - 0.2f) / 0.2f * UE_PI) * 0.6f;
			F.Gulp = FMath::Clamp((T - 0.25f) / 0.7f, 0.f, 1.f);
			F.Target = F.Pos + Dir(F.Yaw) * 300;
			F.WantSpeed = Kinds[F.Kind].Move->CruiseSpeed * 0.5f;
			if (T >= 1) { F.Gulp = 0; F.Gape = 0; Enter(F, EAquaticState::Wander, 14); PickWander(F); }
		}
		else if (F.State != EAquaticState::Hunt)
		{
			F.Gape = FMath::Max(0.f, F.Gape - Dt * 3.f);
		}
		Swim(F, Dt);
		Animate(F, Dt);
	}
	for (FAquaticSchool& Sc : Schools)
		if (bTesting || !Asleep(Sc.Leaders[0].Kind)) UpdateSchool(Sc, Dt);

	DecisionWindow += Dt;
	if (DecisionWindow >= 1)
	{
		Stats.DecisionsPerSecond = Decisions / DecisionWindow;
		Decisions = 0; DecisionWindow = 0;
	}
}

// ------------------------------------------------------------------ decisions

void AAquaticLifeManager::Enter(FAquaticSwimmer& S, EAquaticState State, float Limit)
{
	S.State = State; S.StateTime = 0; S.StateLimit = Limit;
	S.bExactZ = State == EAquaticState::Approach || State == EAquaticState::Linger || State == EAquaticState::Hide || State == EAquaticState::Hunt;
	S.Progress = S.Pos; S.ProgressClock = 0;
}

bool AAquaticLifeManager::PickWander(FAquaticSwimmer& S)
{
	const FAquaticKind& K = Kinds[S.Kind];
	const FVector C(K.Center, S.Pos.Z);
	const bool bOutside = Dist2D(S.Pos, C) > K.Radius;
	float Best = -1;
	FVector Pick = C;
	for (int32 i = 0; i < 12; ++i)
	{
		FVector P;
		if (bOutside || i >= 6) P = C + Dir(Rng.FRandRange(0, 360)) * K.Radius * FMath::Sqrt(Rng.FRand()) * 0.9f;
		else P = S.Pos + Dir(S.Yaw + Rng.FRandRange(-100, 100)) * Rng.FRandRange(0.35f, 0.9f) * K.Radius;
		if (Dist2D(P, C) > K.Radius || Dist2D(P, S.Pos) < 150 || !Open(K, P)) continue;
		const float Sc = Score(K, P) * Rng.FRandRange(0.6f, 1.4f);
		if (Sc > Best && PathClear(K, S.Pos, P)) { Best = Sc; Pick = P; }
	}
	if (Best < 0)
	{
		// No direct route: take the reachable hop that ends nearest home.
		for (int32 i = 0; i < 16; ++i)
		{
			const FVector D = Dir(i * 22.5f + Rng.FRandRange(-8, 8));
			float r = 0;
			while (r < 500 && Open(K, S.Pos + D * (r + 25))) r += 25;
			if (r < 100) continue;
			const FVector P = S.Pos + D * r * 0.85f;
			const float Sc = r / 500.f + 2.f / (1 + Dist2D(P, C) / 300.f) + Rng.FRand() * 0.3f;
			if (Sc > Best) { Best = Sc; Pick = P; }
		}
	}
	S.ZBias = Rng.FRandRange(-1, 1) * K.Move->DepthWander;
	Pick.Z = PreferredZ(S, Pick, S.ZBias);
	S.Target = Pick;
	return Best >= 0;
}

bool AAquaticLifeManager::PickFeature(FAquaticSwimmer& S, bool bShelter)
{
	const FAquaticKind& K = Kinds[S.Kind];
	const FAquaticNav& N = Navs[K.Nav];
	const FVector C(K.Center, 0);
	const FVector Away = (S.Pos - S.Threat).GetSafeNormal2D();
	float Best = 0;
	FVector Pick = S.Pos;
	const int32 Num = K.Features.Num();
	const int32 Start = Num ? Rng.RandHelper(Num) : 0;
	for (int32 n = 0; n < FMath::Min(Num, 24); ++n)
	{
		const FAquaticFeature& Ft = Env->Features[K.Features[(Start + n) % Num]];
		const float D = Dist2D(Ft.Location, S.Pos);
		float Sc;
		FVector Out;
		if (bShelter)
		{
			if (D > K.Mind->ShelterRange) continue;
			const float Along = FVector::DotProduct((Ft.Location - S.Pos).GetSafeNormal2D(), Away);
			if (Along < -0.2f && D > Ft.Radius + 100) continue;
			Sc = (1.2f - D / K.Mind->ShelterRange) * (1 + Along) * (Ft.Type == EAquaticFeatureType::Weed ? 0.5f : 1.f);
			Out = (Ft.Location - S.Threat).GetSafeNormal2D();   // far side
		}
		else
		{
			if (Dist2D(Ft.Location, C) > K.Radius * 1.1f || D < 100 || (!bShelter && D < 180)) continue;
			const float A = Ft.Type == EAquaticFeatureType::Coral ? K.Home->CoralAffinity : Ft.Type == EAquaticFeatureType::Weed ? K.Home->WeedAffinity : K.Home->RockAffinity;
			Sc = A * Rng.FRandRange(0.3f, 1.3f) / (1 + D / 600.f);
			Out = (S.Pos - Ft.Location).GetSafeNormal2D().RotateAngleAxis(Rng.FRandRange(-50, 50), FVector::UpVector);
		}
		if (Sc <= Best) continue;
		for (int32 t = 0; t < 5; ++t)
		{
			FVector P = Ft.Location + Out.RotateAngleAxis(t * 35.f * (t % 2 ? 1 : -1), FVector::UpVector) * (Ft.Radius + N.HalfLength + Env->CellSize * 1.5f);
			if ((!bShelter && Dist2D(P, S.Pos) < 150) || !Open(K, P) || !PathClear(K, S.Pos, P)) continue;
			const float Lo = LowAt(N, P);
			P.Z = FMath::Clamp(bShelter ? Lo + 5 : FMath::Max(Lo + 10, float(Ft.Location.Z) - 20), Lo, N.High);
			Best = Sc; Pick = P;
			break;
		}
	}
	if (Best <= 0) return false;
	S.Target = Pick;
	return true;
}

void AAquaticLifeManager::Sense(FAquaticSwimmer& S, float Dt, int32 Self)
{
	const FAquaticKind& K = Kinds[S.Kind];
	const UAquaticBehaviourProfile& M = *K.Mind;
	S.Ignore -= Dt;
	S.bThreat = false;
	const float Nerve = 0.85f + 0.3f * FMath::Frac(S.Seed * 7.13f);
	const float Hold = Afraid(S) ? 1.25f : 1.f;
	float Closest = 1.f;
	bool bDoomed = false;
	if (S.Ignore <= 0)
	{
		for (const FAquaticDisturbance& B : Boats)
		{
			const float Sp = B.Vel.Size2D();
			if (Sp < MinBoatSpeed) continue;
			// Look along the path ahead of the hull.
			FVector A = B.Pos, E = B.Pos + B.Vel * 1.2f, P = S.Pos;
			A.Z = E.Z = P.Z = 0;
			const FVector Near = FMath::ClosestPointOnSegment(P, A, E);
			const float R = (M.BoatAwareness * Nerve + B.Radius) * Hold * FMath::GetMappedRangeValueClamped(FVector2f(MinBoatSpeed, 300), FVector2f(0.6f, 1.f), Sp);
			const float D = (Dist2D(P, Near) + FMath::Max(0.f, Water - float(S.Pos.Z) - 300) * 0.8f) / R;
			if (D < Closest) { Closest = D; S.bThreat = true; S.Threat = B.Pos; S.ThreatVel = B.Vel; }
		}
		if (M.PredatorAwareness > 0)
		{
			for (int32 p : Predators)
			{
				const FAquaticFish& H = Fish[p];
				if (H.State != EAquaticState::Hunt || p == Self) continue;
				if (!Fish.IsValidIndex(H.Prey.Index)) continue;
				const int32 PreySchool = Fish[H.Prey.Index].School;
				const bool bMine = Self >= 0 ? H.Prey.Index == Self : (PreySchool != INDEX_NONE && &Schools[PreySchool].Leaders[0] == &S);
				// Bystanders notice late; doomed prey notices later still.
				float R = M.PredatorAwareness * Nerve * Hold * (bMine ? 1.f : 0.6f);
				if (bMine && H.bWillCatch) R *= 0.6f;
				const float D = FVector::Dist(H.Pos, S.Pos) / R;
				if (D < Closest || (bMine && D < 1))
				{
					Closest = FMath::Min(Closest, D); S.bThreat = true; S.Threat = H.Pos; S.ThreatVel = Dir(H.Yaw) * H.Speed;
					bDoomed = bMine && H.bWillCatch;
				}
			}
		}
	}

	if (S.bThreat)
	{
		if (!Afraid(S))
		{
			if (S.Alarm < 0) S.Alarm = Rand(M.ReactionDelay) * (0.5f + Closest);
			S.Alarm -= Dt;
			if (S.Alarm > 0) return;
			if (Self >= 0 && S.State == EAquaticState::Hunt) EndHunt(Self);
			S.bDoomed = bDoomed;
			S.FleeTime = 0;
			S.bShelter = !bDoomed && Rng.FRand() < M.ShelterChance && PickFeature(S, true);
			Enter(S, S.bShelter ? EAquaticState::Hide : EAquaticState::Flee, M.MaxFleeTime);
		}
		S.Fear = 1;
	}
	else
	{
		S.Alarm = -1;
		S.Fear = FMath::Max(0.f, S.Fear - Dt / FMath::Max(M.CalmDownTime, 0.1f));
	}
	if (!Afraid(S)) return;

	S.FleeTime += Dt;
	if (S.FleeTime > M.MaxFleeTime) { S.Ignore = 6; S.Fear = 0; S.bThreat = false; }
	if (S.Fear <= 0)
	{
		S.bShelter = S.bDoomed = false;
		Enter(S, EAquaticState::Wander, 14);
		PickWander(S);
		return;
	}
	const float Calm = FMath::SmoothStep(0.f, 0.8f, S.Fear);
	if (S.State == EAquaticState::Hide)
	{
		const float D = Dist2D(S.Pos, S.Target);
		S.WantSpeed = D < 60 ? K.Move->CruiseSpeed * 0.15f : FMath::Lerp(K.Move->CruiseSpeed, K.Move->BurstSpeed, Calm) * FMath::Clamp(D / 150.f, 0.4f, 1.f);
		S.bUrgent = D >= 60;
		// A threat sitting on the hiding place flushes the fish out.
		if (S.bThreat && Dist2D(S.Threat, S.Pos) < 150 && S.StateTime > 2) { S.bShelter = false; Enter(S, EAquaticState::Flee, M.MaxFleeTime); }
		return;
	}
	if (S.bThreat)
	{
		FVector Away = (S.Pos - S.Threat).GetSafeNormal2D();
		const FVector Path = S.ThreatVel.GetSafeNormal2D();
		if (!Path.IsNearlyZero() && !S.bDoomed)
		{
			// Leave the path sideways.
			FVector Lat(-Path.Y, Path.X, 0);
			const float Side = FVector::DotProduct(Lat, Away);
			if (FMath::Abs(Side) < 0.05f ? S.Side < 0 : Side < 0) Lat = -Lat;
			Away = (Lat * 1.2f + Away * 0.6f).GetSafeNormal2D();
		}
		if (S.bDoomed) Away = Away.RotateAngleAxis(25 * S.Side, FVector::UpVector);
		const float Base = YawOf(Away);
		S.Target = S.Pos + Away * 500;
		for (int32 i = 0; i < 9; ++i)
		{
			const FVector P = S.Pos + Dir(Base + ((i + 1) / 2) * 30.f * (i % 2 ? S.Side : -S.Side)) * 350;
			if (PathClear(K, S.Pos, P)) { S.Target = P; break; }
		}
		S.ZBias = 0.25f;
	}
	else if (Dist2D(S.Pos, S.Target) < 120) PickWander(S);
	S.bUrgent = S.Fear > 0.5f;
	S.WantSpeed = FMath::Lerp(K.Move->CruiseSpeed, K.Move->BurstSpeed * (S.bDoomed ? 0.8f : 1.f), Calm);
}

void AAquaticLifeManager::Think(FAquaticSwimmer& S, float Dt, int32 Self)
{
	++Decisions;
	const FAquaticKind& K = Kinds[S.Kind];
	const UAquaticBehaviourProfile& M = *K.Mind;
	if (S.State == EAquaticState::Feed) return;

	if (Self >= 0)
	{
		FAquaticFish& F = Fish[Self];
		F.Push = FVector::ZeroVector;
		for (int32 o : Individuals)
		{
			const FAquaticFish& O = Fish[o];
			if (o == Self || !Alive(O) || F.Prey.Index == o || F.HuntedBy == o) continue;
			const float R = (F.Length + O.Length) * 0.9f;
			const FVector D = F.Pos - O.Pos;
			const float L = D.Size();
			if (L < R && L > 1) F.Push += D / L * (1 - L / R);
		}
		F.HuntClock -= Dt;
	}

	Sense(S, Dt, Self);
	if (S.State == EAquaticState::Hunt) return;

	// Recover from being wedged somewhere.
	S.ProgressClock += Dt;
	if (S.ProgressClock > 5)
	{
		const bool bMoving = S.WantSpeed > K.Move->CruiseSpeed * 0.5f;
		if (bMoving && Dist2D(S.Pos, S.Progress) < K.Move->CruiseSpeed * 0.6f)
		{
			++Stats.Unstuck;
			UE_LOG(LogAquaticLife, Verbose, TEXT("Unstuck %s state %d at %s"), *K.Label.ToString(), int32(S.State), *S.Pos.ToString());
			S.Side = -S.Side;
			if (Afraid(S)) { S.bShelter = false; Enter(S, EAquaticState::Flee, M.MaxFleeTime); S.bThreat = false; }
			else Enter(S, EAquaticState::Wander, 10);
			float Far = 0;
			for (int32 i = 0; i < 16; ++i)
			{
				const FVector D = Dir(i * 22.5f);
				float r = 0;
				while (r < 600 && Open(K, S.Pos + D * (r + 50))) r += 50;
				if (r > Far) { Far = r; S.Target = S.Pos + D * r; }
			}
			S.WantSpeed = K.Move->CruiseSpeed;
		}
		S.Progress = S.Pos; S.ProgressClock = 0;
	}
	if (Afraid(S)) return;
	S.bUrgent = false;

	if (Self >= 0 && M.bHunts && Fish[Self].HuntClock <= 0 && S.State != EAquaticState::Feed)
	{
		Fish[Self].HuntClock = 3;
		if (ActiveHunts < Population->MaxConcurrentHunts && Clock - LastHunt > Population->MinTimeBetweenHunts)
		{
			int32 Pick = INDEX_NONE;
			float Best = M.HuntRange;
			for (int32 o = 0; o < Fish.Num(); ++o)
			{
				const FAquaticFish& O = Fish[o];
				if (o == Self || !Alive(O) || O.HuntedBy != INDEX_NONE || O.Visible < 1 || Afraid(O)) continue;
				const float D = FVector::Dist(O.Pos, S.Pos);
				if (D >= Best || D < 400) continue;
				const FAquaticKind& OK = Kinds[O.Kind];
				if (!OK.Species->Tags.ContainsByPredicate([&M](FName T) { return M.PreyTags.Contains(T); })) continue;
				if (!Open(K, O.Pos) || !PathClear(K, S.Pos, O.Pos)) continue;
				Best = D; Pick = o;
			}
			if (Pick != INDEX_NONE && StartHunt(Self, Pick, Rng.FRand() < M.CatchChance, false)) return;
		}
	}

	const float D = Dist2D(S.Pos, S.Target);
	const float Arrive = FMath::Max(80.f, Navs[K.Nav].HalfLength * 2.5f);
	switch (S.State)
	{
	case EAquaticState::Approach:
		S.WantSpeed = K.Move->CruiseSpeed * FMath::Clamp(D / 250.f, 0.45f, 1.f);
		if (D < Arrive) Enter(S, EAquaticState::Linger, Rand(M.LingerTime));
		else if (S.StateTime > S.StateLimit)
		{
			// Swim on before visiting anything else.
			Enter(S, EAquaticState::Wander, 14); PickWander(S); S.bRested = true;
		}
		break;
	case EAquaticState::Linger:
		S.WantSpeed = K.Move->CruiseSpeed * 0.2f;
		if (S.StateTime > S.StateLimit) { Enter(S, EAquaticState::Wander, 14); PickWander(S); }
		break;
	default:
		S.WantSpeed = K.Move->CruiseSpeed;
		if (D < Arrive || S.StateTime > S.StateLimit)
		{
			const bool bVisit = !S.bRested && Rng.FRand() < M.Curiosity;
			S.bRested = false;
			if (bVisit && PickFeature(S, false)) Enter(S, EAquaticState::Approach, 12);
			else { Enter(S, EAquaticState::Wander, 16); PickWander(S); }
		}
	}
}

// ------------------------------------------------------------------ motion

void AAquaticLifeManager::Steer(FAquaticSwimmer& S)
{
	const FAquaticKind& K = Kinds[S.Kind];
	const FAquaticNav& N = Navs[K.Nav];
	FVector To = S.Target - S.Pos; To.Z = 0;
	const float D = To.Size();
	FVector Want = D > 20 ? To / D : Dir(S.Yaw);
	Want = (Want + S.Push.GetSafeNormal2D() * FMath::Min(1.5f, float(S.Push.Size2D()) * 2)).GetSafeNormal2D();
	if (Want.IsNearlyZero()) Want = Dir(S.Yaw);
	const float Base = YawOf(Want);
	const float Look = FMath::Clamp(FMath::Max(N.HalfLength * 3, S.Speed * 1.3f), 100.f, 450.f);
	const float Reach = FMath::Min(Look, FMath::Max(D, 60.f));
	S.SteerYaw = Base;
	if (!PathClear(K, S.Pos, S.Pos + Want * Reach))
	{
		bool bFound = false;
		for (float Scale : { 1.f, 0.5f })
		{
			for (int32 i = 1; i <= 12 && !bFound; ++i)
			{
				const float Sign = i % 2 ? S.Side : -S.Side;
				const float Yaw = Base + Sign * 25.f * ((i + 1) / 2);
				if (PathClear(K, S.Pos, S.Pos + Dir(Yaw) * Look * Scale))
				{
					S.SteerYaw = Yaw; S.Side = Sign; bFound = true;
				}
			}
			if (bFound) break;
		}
	}
	const FVector Ahead = S.Pos + Dir(S.SteerYaw) * Look;
	float Lo = LowAt(N, S.Pos);
	if (Open(K, Ahead)) Lo = FMath::Max(Lo, LowAt(N, Ahead));
	const FVector Mid = (S.Pos + Ahead) * 0.5f;
	if (Open(K, Mid)) Lo = FMath::Max(Lo, LowAt(N, Mid));
	const float Z = S.bExactZ ? float(S.Target.Z) : PreferredZ(S, S.Pos, S.ZBias);
	S.SteerZ = FMath::Clamp(FMath::Max(Z, Lo + (S.bExactZ ? 0.f : 5.f)), LowAt(N, S.Pos), N.High);
}

void AAquaticLifeManager::Swim(FAquaticSwimmer& S, float Dt)
{
	const FAquaticKind& K = Kinds[S.Kind];
	const UAquaticMovementProfile& M = *K.Move;
	const FAquaticNav& N = Navs[K.Nav];

	S.SteerClock -= Dt;
	if (S.SteerClock <= 0) { S.SteerClock = 0.1f; Steer(S); }

	float Want = S.WantSpeed * (S.bDoomed && S.bThreat && Dist2D(S.Pos, S.Threat) < 350 ? 0.6f : 1.f);
	if (!S.bUrgent && M.BurstAmount > 0)
	{
		const float Ph = FMath::Frac(Clock / FMath::Max(M.BurstPeriod, 0.5f) + S.Seed);
		Want *= FMath::Lerp(1.f, Ph < 0.35f ? 1.9f : 0.5f, M.BurstAmount);
	}
	const float Err = Delta(S.Yaw, S.SteerYaw);
	Want *= FMath::GetMappedRangeValueClamped(FVector2f(50, 150), FVector2f(1.f, 0.4f), FMath::Abs(Err));
	const float Acc = M.Acceleration * (S.bUrgent ? 1.8f : 1.f);
	S.Speed = FMath::FInterpConstantTo(S.Speed, Want, Dt, Acc);

	const float MaxRate = M.TurnRate * (S.bUrgent ? 1.7f : 1.f);
	const float WantRate = FMath::Clamp(Err * 2.2f, -MaxRate, MaxRate);
	S.YawRate = FMath::Lerp(S.YawRate, WantRate, Ease(M.TurnResponse * (S.bUrgent ? 2.f : 1.f), Dt));
	S.Yaw = FRotator::NormalizeAxis(S.Yaw + S.YawRate * Dt);

	const float MaxClimb = FMath::Max(40.f, FMath::Max(S.Speed, M.CruiseSpeed) * FMath::Tan(FMath::DegreesToRadians(M.MaxPitch)) * (S.bUrgent ? 1.6f : 1.2f));
	FVector Next = S.Pos + Dir(S.Yaw) * S.Speed * Dt;
	if (!Open(K, Next))
	{
		const FVector X(Next.X, S.Pos.Y, S.Pos.Z), Y(S.Pos.X, Next.Y, S.Pos.Z);
		Next = Open(K, X) ? X : Open(K, Y) ? Y : S.Pos;
		S.Blocked += Dt;
		S.SteerClock = 0;
	}
	else S.Blocked = FMath::Max(0.f, S.Blocked - Dt);

	float Lo = LowAt(N, Next);
	const float Rise = FMath::Max(MaxClimb, 120.f) * Dt;
	if (Lo - S.Pos.Z > Rise)
	{
		// Too steep to take at this speed: slow down and climb.
		const float F = FMath::Clamp(Rise / float(Lo - S.Pos.Z), 0.f, 1.f);
		Next = FMath::Lerp(S.Pos, Next, F);
		Lo = LowAt(N, Next);
	}
	const float WantClimb = FMath::Clamp((S.SteerZ - float(S.Pos.Z)) * 1.5f + float(S.Push.Z) * 40, -MaxClimb, MaxClimb);
	S.Climb = FMath::Lerp(S.Climb, WantClimb, Ease(3.f, Dt));
	Next.Z = FMath::Clamp(float(S.Pos.Z) + S.Climb * Dt, Lo, FMath::Max(Lo, N.High));
	const float Real = (Next.Z - S.Pos.Z) / Dt;
	S.Pos = Next;

	const float Pitch = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Real, FMath::Max(S.Speed, 40.f))), -M.MaxPitch, M.MaxPitch);
	S.Pitch = FMath::Lerp(S.Pitch, Pitch, Ease(4.f, Dt));
	S.Roll = FMath::Lerp(S.Roll, FMath::Clamp(S.YawRate / FMath::Max(M.TurnRate, 1.f), -1.f, 1.f) * M.Bank, Ease(4.f, Dt));
}

void AAquaticLifeManager::Animate(FAquaticFish& F, float Dt)
{
	const UAquaticMovementProfile& M = *Kinds[F.Kind].Move;
	const float Effort = FMath::Clamp(F.Speed / FMath::Max(M.CruiseSpeed, 1.f), 0.f, 3.f);
	const float Pushing = F.WantSpeed > F.Speed + 5 ? 0.3f : 0.f;
	F.Phase = FMath::Fmod(F.Phase + Dt * UE_TWO_PI * M.TailBeat * (0.45f + 0.55f * Effort + Pushing), UE_TWO_PI * 64);
	F.Swing = FMath::Lerp(F.Swing, M.TailSwing * (0.4f + 0.6f * FMath::Min(Effort, 1.8f) + Pushing), Ease(5.f, Dt));
	float Bend = FMath::Clamp(F.YawRate / 120.f, -1.f, 1.f);
	if (F.State == EAquaticState::Feed) Bend = FMath::Sin(F.StateTime * 16) * 0.8f * FMath::Max(0.f, 1 - F.StateTime / F.StateLimit);
	F.Bend = FMath::Lerp(F.Bend, Bend, Ease(F.State == EAquaticState::Feed ? 20.f : 6.f, Dt));
}

// ------------------------------------------------------------------ hunting

FAquaticFish* AAquaticLifeManager::Resolve(const FAquaticHandle& H)
{
	return Fish.IsValidIndex(H.Index) && Fish[H.Index].Generation == H.Generation && Alive(Fish[H.Index]) ? &Fish[H.Index] : nullptr;
}

FVector AAquaticLifeManager::Mouth(const FAquaticFish& F) const
{
	return F.Pos + FRotator(F.Pitch, F.Yaw, 0).Vector() * F.Length * 0.45f;
}

bool AAquaticLifeManager::StartHunt(int32 Predator, int32 Prey, bool bCatch, bool bForced)
{
	if (!Fish.IsValidIndex(Predator) || !Fish.IsValidIndex(Prey) || Predator == Prey) return false;
	FAquaticFish& H = Fish[Predator];
	FAquaticFish& P = Fish[Prey];
	if (!Kinds[H.Kind].Mind->bHunts || H.School != INDEX_NONE || !Alive(H) || !Alive(P) || P.HuntedBy != INDEX_NONE || H.HuntedBy != INDEX_NONE) return false;
	if (H.State == EAquaticState::Hunt || P.State == EAquaticState::Hunt || H.State == EAquaticState::Feed) return false;
	H.Prey = { Prey, P.Generation };
	P.HuntedBy = Predator;
	H.bWillCatch = bCatch; H.bForced = bForced;
	H.Fear = 0; H.bShelter = false; H.bUrgent = true;
	H.Target = P.Pos;
	Enter(H, EAquaticState::Hunt, Kinds[H.Kind].Mind->HuntPatience * (bForced ? 2.f : bCatch ? 1.4f : 1.f));
	++ActiveHunts; ++Stats.Hunts; LastHunt = Clock;
	return true;
}

void AAquaticLifeManager::EndHunt(int32 Predator)
{
	FAquaticFish& H = Fish[Predator];
	if (H.State != EAquaticState::Hunt) return;
	if (FAquaticFish* P = Resolve(H.Prey)) { P->HuntedBy = INDEX_NONE; P->bDoomed = false; }
	H.Prey.Reset();
	H.bUrgent = H.bForced = false;
	H.HuntClock = Rand(Kinds[H.Kind].Mind->HuntInterval);
	--ActiveHunts;
	LastHunt = Clock;
	Enter(H, EAquaticState::Wander, 14);
	PickWander(H);
}

bool AAquaticLifeManager::Consume(int32 Prey, int32 Predator)
{
	FAquaticFish& P = Fish[Prey];
	if (!Alive(P)) return false;
	if (P.State == EAquaticState::Hunt) EndHunt(Prey);
	if (Fish.IsValidIndex(P.HuntedBy)) EndHunt(P.HuntedBy);
	++P.Generation;   // every outstanding handle is now stale
	P.HuntedBy = INDEX_NONE;
	P.Fear = 0; P.bShelter = P.bDoomed = P.bUrgent = false;
	P.EatenBy = Fish.IsValidIndex(Predator) ? FAquaticHandle{ Predator, Fish[Predator].Generation } : FAquaticHandle();
	Enter(P, EAquaticState::Eaten, 0.3f);
	return true;
}

void AAquaticLifeManager::Respawn(FAquaticFish& F)
{
	const FAquaticKind& K = Kinds[F.Kind];
	F.Alarm = -1; F.Ignore = 5; F.YawRate = F.Climb = F.Pitch = F.Roll = 0;
	F.Visible = 0.01f;
	F.Speed = F.WantSpeed = K.Move->CruiseSpeed;
	Enter(F, EAquaticState::Wander, 14);
	if (F.School != INDEX_NONE) PlaceMember(Schools[F.School], F);
	else
	{
		F.Pos = FVector(K.Center, 0);
		if (PickWander(F)) F.Pos = F.Target;
		F.Pos.Z = PreferredZ(F, F.Pos);
		PickWander(F);
	}
	F.Progress = F.Pos;
	++Stats.Respawns;
}

void AAquaticLifeManager::UpdateHunt(int32 Predator, float Dt)
{
	FAquaticFish& H = Fish[Predator];
	FAquaticFish* P = Resolve(H.Prey);
	const FAquaticKind& K = Kinds[H.Kind];
	if (!P) { ++Stats.Escapes; EndHunt(Predator); return; }
	const UAquaticMovementProfile& PM = *Kinds[P->Kind].Move;
	const FVector M = Mouth(H);
	const float D = FVector::Dist(M, P->Pos);
	const FAquaticSwimmer& Mind = P->School != INDEX_NONE ? Schools[P->School].Leaders[0] : *P;
	const bool bSafe = Mind.State == EAquaticState::Hide && Dist2D(Mind.Pos, Mind.Target) < 120;
	const bool bMissed = !H.bWillCatch && (D < H.Length * 0.9f || bSafe);
	if (H.StateTime > H.StateLimit || bMissed || (!H.bForced && !H.bWillCatch && !Open(K, P->Pos) && H.StateTime > 3))
	{
		++Stats.Escapes;
		EndHunt(Predator);
		return;
	}
	const FVector PV = Dir(P->Yaw) * P->Speed;
	H.Target = P->Pos + PV * FMath::Clamp(D / 600.f, 0.f, 0.6f);
	if (!Open(K, H.Target)) { H.Target = P->Pos; NearestOpen(K, H.Target, 400); }
	// Stalk at first, then rush.
	const float Rush = H.bWillCatch ? FMath::Max(K.Move->BurstSpeed, PM.BurstSpeed * 1.35f) : FMath::Min(K.Move->BurstSpeed, PM.BurstSpeed * 1.25f);
	H.WantSpeed = FMath::Lerp(K.Move->CruiseSpeed * 1.3f, Rush, FMath::Clamp(H.StateTime / 1.2f, 0.f, 1.f));
	if (D < H.Length * 2.5f && PathClear(K, H.Pos, H.Target))
	{
		H.SteerYaw = YawOf(H.Target - H.Pos);
		H.SteerZ = H.Target.Z;
		H.SteerClock = 0.05f;
	}
	const float Gape = FMath::GetMappedRangeValueClamped(FVector2f(H.Length * 0.4f, H.Length * 2.f), FVector2f(1, 0), D);
	H.Gape = FMath::FInterpConstantTo(H.Gape, Gape, Dt, 4.f);

	// Doomed prey tires and drifts into the hunter's line in the last moment.
	if (H.bWillCatch && D < H.Length * 1.5f)
	{
		P->Pos.Z += FMath::Clamp((M.Z - P->Pos.Z) * Ease(4.f, Dt), -120.0 * Dt, 120.0 * Dt);
		const FAquaticNav& PN = Navs[Kinds[P->Kind].Nav];
		P->Pos.Z = FMath::Clamp(float(P->Pos.Z), LowAt(PN, P->Pos), FMath::Max(LowAt(PN, P->Pos), PN.High));
	}
	const float Reach = H.Length * 0.12f + P->Length * 0.4f;
	const bool bCaught = D < Reach || (H.bWillCatch && Dist2D(M, P->Pos) < Reach && FMath::Abs(M.Z - P->Pos.Z) < H.Length * 0.35f)
		|| (H.bWillCatch && (H.bForced ? H.StateTime > 4 : H.StateTime > 3) && D < H.Length * 0.5f);
	if (H.bWillCatch && bCaught)
	{
		const int32 Prey = H.Prey.Index;
		if (Consume(Prey, Predator))
		{
			++Stats.Catches;
			H.Gape = 1;
			Enter(H, EAquaticState::Feed, K.Mind->FeedDuration);
		}
	}
}

// ------------------------------------------------------------------ schools

void AAquaticLifeManager::PlaceMember(FAquaticSchool& Sc, FAquaticFish& F)
{
	const FAquaticSwimmer& L = Sc.Leaders[F.Group];
	const FAquaticKind& K = Kinds[F.Kind];
	const FAquaticNav& N = Navs[K.Nav];
	FVector O = F.Offset.RotateAngleAxis(L.Yaw, FVector::UpVector) * Sc.Spread;
	F.Pos = L.Pos + O;
	for (int32 i = 0; i < 6 && !PathClear(K, L.Pos, F.Pos); ++i) { O *= 0.5f; F.Pos = L.Pos + O; }
	if (!Open(K, F.Pos)) F.Pos = L.Pos;
	F.Pos.Z = FMath::Clamp(float(F.Pos.Z), LowAt(N, F.Pos), N.High);
	F.Yaw = L.Yaw;
	F.Speed = L.Speed;
	F.Vel = Dir(L.Yaw) * L.Speed;
}

void AAquaticLifeManager::UpdateSchool(FAquaticSchool& Sc, float Dt)
{
	FAquaticSwimmer& L = Sc.Leaders[0];
	const FAquaticKind& K = Kinds[L.Kind];
	const UAquaticBehaviourProfile& M = *K.Mind;
	const UAquaticMovementProfile& Mv = *K.Move;
	const FAquaticNav& N = Navs[K.Nav];

	L.StateTime += Dt;
	L.ThinkClock -= Dt;
	const bool bWasAfraid = Afraid(L);
	if (L.ThinkClock <= 0)
	{
		const float Interval = 1.f / FMath::Max(DecisionRate, 0.5f);
		L.ThinkClock += Interval;
		Think(L, Interval, INDEX_NONE);
	}
	const bool bAfraid = Afraid(L);
	if (bAfraid && !bWasAfraid && !L.bShelter && Sc.Leaders.Num() > 1) Sc.SplitLeft = 2.5f;

	Sc.SpreadClock -= Dt;
	if (Sc.SpreadClock <= 0) { Sc.SpreadClock = Rng.FRandRange(5, 11); Sc.WantSpread = Rand(M.SpreadRange); }
	const float Spread = bAfraid ? FMath::Lerp(float(M.SpreadRange.X), 1.9f, FMath::SmoothStep(0.6f, 1.f, L.Fear)) : Sc.WantSpread;
	Sc.Spread = FMath::Lerp(Sc.Spread, Spread, Ease(bAfraid ? 3.f : 0.6f, Dt));

	if (Sc.SplitLeft > 0) Sc.SplitLeft -= Dt;
	else if ((Sc.SplitClock -= Dt) <= 0 && Sc.Leaders.Num() > 1)
	{
		Sc.SplitClock = Rand(M.SplitInterval);
		Sc.SplitLeft = Rand(M.SplitDuration);
	}
	const bool bSplit = Sc.SplitLeft > 0 && L.State != EAquaticState::Hide;
	Swim(L, Dt);

	for (int32 g = 1; g < Sc.Leaders.Num(); ++g)
	{
		FAquaticSwimmer& G = Sc.Leaders[g];
		G.StateTime += Dt;
		const float Sign = g % 2 ? 1.f : -1.f;
		if (bSplit)
		{
			if (G.State != EAquaticState::Approach || Dist2D(G.Pos, G.Target) < 100)
			{
				Enter(G, EAquaticState::Approach, 10);
				G.bExactZ = false;
				G.Target = L.Target;
				for (int32 t = 0; t < 6; ++t)
				{
					const FVector P = G.Pos + Dir(L.Yaw + Sign * (55 + 20 * t)) * (Sc.Extent * 2 + 250);
					if (PathClear(K, G.Pos, P) && Dist2D(P, L.Pos) < 800) { G.Target = P; break; }
				}
			}
			G.WantSpeed = L.WantSpeed;
			G.bUrgent = L.bUrgent;
			G.ZBias = L.ZBias;
		}
		else
		{
			if (G.State == EAquaticState::Approach) { Enter(G, EAquaticState::Wander, 10); G.bExactZ = true; }
			G.bExactZ = true;
			const float D = Dist2D(G.Pos, L.Pos);
			G.Target = L.Pos + Dir(L.Yaw) * FMath::Clamp(D, 80.f, 250.f);
			if (!Open(K, G.Target)) G.Target = L.Pos;
			G.Target.Z = L.Pos.Z;
			const float Ahead = FVector::DotProduct(L.Pos - G.Pos, Dir(L.Yaw));
			G.WantSpeed = FMath::Clamp(L.Speed + Ahead * 1.5f + FMath::Max(0.f, D - 100) * 0.8f, 10.f, Mv.BurstSpeed * 1.3f);
			G.bUrgent = L.bUrgent || D > 150;
			Swim(G, Dt);
			// Once close, ease onto the main leader so the school is one body.
			if (D < 250)
			{
				const FVector Pull = FMath::Lerp(G.Pos, L.Pos, Ease(2.5f, Dt));
				if (Open(K, Pull)) { G.Pos = Pull; G.Pos.Z = FMath::Max(float(G.Pos.Z), LowAt(N, G.Pos)); }
				G.Yaw = FRotator::NormalizeAxis(G.Yaw + Delta(G.Yaw, L.Yaw) * Ease(3.f, Dt));
			}
			continue;
		}
		Swim(G, Dt);
	}
	for (int32 g = 0; g < Sc.Leaders.Num(); ++g)
		Sc.FrameYaw[g] = FRotator::NormalizeAxis(Sc.FrameYaw[g] + Delta(Sc.FrameYaw[g], Sc.Leaders[g].Yaw) * Ease(1.5f, Dt));

	const float Gap = M.Spacing;
	for (int32 i : Sc.Members)
	{
		FAquaticFish& F = Fish[i];
		F.StateTime += Dt;
		if (F.State == EAquaticState::Gone)
		{
			if (Population->RespawnDelay > 0 && F.StateTime > Population->RespawnDelay) Respawn(F);
			continue;
		}
		if (F.State == EAquaticState::Eaten)
		{
			if (FAquaticFish* E = Resolve(F.EatenBy)) F.Pos = FMath::Lerp(F.Pos, Mouth(*E) - Dir(E->Yaw) * E->Length * 0.12f, Ease(18.f, Dt));
			F.Visible = FMath::Max(0.f, 1 - FMath::Square(F.StateTime / 0.3f));
			if (F.Visible <= 0) { Enter(F, EAquaticState::Gone, 0); F.EatenBy.Reset(); }
			continue;
		}
		F.Visible = FMath::Min(1.f, F.Visible + Dt * 0.7f);
		F.State = L.State; F.Fear = L.Fear; F.bShelter = L.bShelter;

		const FAquaticSwimmer& G = Sc.Leaders[F.Group];
		const float T = Clock * 0.7f + F.Seed;
		FVector O = F.Offset.RotateAngleAxis(Sc.FrameYaw[F.Group], FVector::UpVector) * Sc.Spread;
		O += FVector(FMath::Sin(T), FMath::Cos(T * 1.3f + F.Seed), FMath::Sin(T * 0.8f) * 0.4f) * Gap * 0.3f;
		FVector Slot = G.Pos + O;
		if (!Open(K, Slot)) Slot = G.Pos + O * 0.4f;
		if (!Open(K, Slot)) Slot = G.Pos;
		Slot.Z = FMath::Clamp(float(Slot.Z), LowAt(N, Slot), N.High);

		const FVector GV = Dir(G.Yaw) * G.Speed + FVector(0, 0, G.Climb);
		FVector Want = GV + (Slot - F.Pos) * (2.2f * F.Lag);
		if (Fish.IsValidIndex(F.Neighbour) && Alive(Fish[F.Neighbour]))
		{
			const FVector D = F.Pos - Fish[F.Neighbour].Pos;
			const float Len = D.Size();
			if (Len > 0.1f && Len < Gap * 0.8f) Want += D / Len * (Gap * 0.8f - Len) * 4;
		}
		Want = Want.GetClampedToMaxSize(Mv.BurstSpeed * 1.4f);
		F.Vel = FMath::Lerp(F.Vel, Want, Ease(bAfraid ? 6.f : 3.5f, Dt));

		FVector Next = F.Pos + F.Vel * Dt;
		if (!Open(K, Next))
		{
			const FVector X(Next.X, F.Pos.Y, Next.Z), Y(F.Pos.X, Next.Y, Next.Z);
			if (Open(K, X)) Next = X;
			else if (Open(K, Y)) Next = Y;
			else Next = FVector(F.Pos.X, F.Pos.Y, Next.Z);
			// Slide back toward the leader.
			const FVector Back = F.Pos + (G.Pos - F.Pos).GetSafeNormal2D() * FMath::Max(G.Speed, 80.f) * Dt;
			if (Open(K, Back)) { Next.X = Back.X; Next.Y = Back.Y; }
		}
		float Lo = LowAt(N, Next);
		const float Rise = 150.f * Dt;
		if (Lo - F.Pos.Z > Rise)
		{
			Next = FMath::Lerp(F.Pos, Next, double(Rise / float(Lo - F.Pos.Z)));
			Lo = LowAt(N, Next);
		}
		Next.Z = FMath::Clamp(float(Next.Z), Lo, FMath::Max(Lo, N.High));
		F.Pos = Next;

		F.Speed = F.Vel.Size2D();
		F.WantSpeed = Want.Size2D();
		const float Face = F.Speed > 25 ? YawOf(F.Vel + Dir(G.Yaw) * 30) : G.Yaw;
		const float MaxRate = bAfraid ? 420.f : 240.f;
		F.YawRate = FMath::Lerp(F.YawRate, FMath::Clamp(Delta(F.Yaw, Face) * 5, -MaxRate, MaxRate), Ease(8.f, Dt));
		F.Yaw = FRotator::NormalizeAxis(F.Yaw + F.YawRate * Dt);
		F.Pitch = FMath::Lerp(F.Pitch, FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(float(F.Vel.Z), FMath::Max(F.Speed, 50.f))), -25.f, 25.f), Ease(4.f, Dt));
		F.Roll = FMath::Lerp(F.Roll, FMath::Clamp(F.YawRate / 150.f, -1.f, 1.f) * Mv.Bank, Ease(4.f, Dt));
		Animate(F, Dt);
	}
}

// ------------------------------------------------------------------ output

void AAquaticLifeManager::Upload()
{
	for (const FAquaticFish& F : Fish)
	{
		FAquaticBatch& B = Batches[F.Batch];
		const float S = FMath::Max(F.Length / 100.f * F.Visible, 0.001f);
		B.Transforms[F.Slot] = FTransform(FRotator(F.Pitch, F.Yaw, F.Roll), F.Pos, FVector(S));
		float* D = &B.Data[F.Slot * NumData];
		D[0] = F.Phase; D[1] = F.Swing; D[2] = F.Bend; D[3] = F.Gape; D[4] = F.Gulp;
	}
	for (int32 b = 0; b < Batches.Num(); ++b)
	{
		Components[b]->SetCustomData(0, Batches[b].Transforms.Num() - 1, Batches[b].Data, false);
		Components[b]->BatchUpdateInstancesTransforms(0, Batches[b].Transforms, true, false, true);
	}
}
