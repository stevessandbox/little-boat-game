// Inspection, staging and self-test support for AAquaticLifeManager.
#include "AquaticLifeManager.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "DynamicRHI.h"
#include "Engine/GameViewportClient.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Misc/App.h"
#include "RenderTimer.h"
#include "UnrealClient.h"

FAquaticStats AAquaticLifeManager::GetStats() const
{
	FAquaticStats S = Stats;
	S.Time = Clock;
	S.Disturbances = Boats.Num();
	auto Count = [&](const FAquaticSwimmer& W)
	{
		if (W.State == EAquaticState::Eaten || W.State == EAquaticState::Gone) return;
		if (!Asleep(W.Kind)) ++S.ActiveBrains;
		if (W.State == EAquaticState::Flee || W.State == EAquaticState::Hide) ++S.Fleeing;
	};
	for (int32 i : Individuals) Count(Fish[i]);
	for (const FAquaticSchool& Sc : Schools) Count(Sc.Leaders[0]);
	return S;
}

FAquaticFishInfo AAquaticLifeManager::GetFish(int32 Index) const
{
	FAquaticFishInfo I;
	if (!Fish.IsValidIndex(Index)) return I;
	const FAquaticFish& F = Fish[Index];
	I.Index = Index; I.Generation = F.Generation;
	I.Species = Kinds[F.Kind].Species->GetFName(); I.Placement = Kinds[F.Kind].Label;
	I.State = F.State; I.Location = F.Pos; I.Yaw = F.Yaw; I.Speed = F.Speed; I.Length = F.Length;
	I.Fear = F.Fear; I.Gape = F.Gape; I.School = F.School; I.Prey = F.Prey.Index; I.bSheltering = F.bShelter;
	return I;
}

FVector AAquaticLifeManager::GetSchoolCenter(int32 School) const
{
	if (!Schools.IsValidIndex(School)) return FVector::ZeroVector;
	FVector Sum = FVector::ZeroVector;
	int32 N = 0;
	for (int32 i : Schools[School].Members)
		if (Fish[i].Visible > 0.5f) { Sum += Fish[i].Pos; ++N; }
	return N ? Sum / N : Schools[School].Leaders[0].Pos;
}

void AAquaticLifeManager::SetAnimationEnabled(bool bEnabled)
{
	for (UInstancedStaticMeshComponent* C : Components) C->SetEvaluateWorldPositionOffset(bEnabled);
}

void AAquaticLifeManager::SetFishVisible(bool bVisible)
{
	for (UInstancedStaticMeshComponent* C : Components) C->SetVisibility(bVisible);
}

int32 AAquaticLifeManager::ForceHunt(int32 Predator, int32 Prey, bool bCatch)
{
	if (!Fish.IsValidIndex(Predator)) return INDEX_NONE;
	if (Prey < 0)
	{
		float Best = UE_BIG_NUMBER;
		for (int32 o = 0; o < Fish.Num(); ++o)
		{
			const FAquaticFish& O = Fish[o];
			if (O.State == EAquaticState::Eaten || O.State == EAquaticState::Gone || O.HuntedBy != INDEX_NONE) continue;
			if (!Kinds[O.Kind].Species->Tags.ContainsByPredicate([&](FName T) { return Kinds[Fish[Predator].Kind].Mind->PreyTags.Contains(T); })) continue;
			const float D = FVector::Dist(O.Pos, Fish[Predator].Pos);
			if (D < Best && Open(Kinds[Fish[Predator].Kind], O.Pos)) { Best = D; Prey = o; }
		}
	}
	return StartHunt(Predator, Prey, bCatch, true) ? Prey : INDEX_NONE;
}

bool AAquaticLifeManager::RemovePrey(int32 Index)
{
	return Fish.IsValidIndex(Index) && Consume(Index, INDEX_NONE);
}

void AAquaticLifeManager::SplitSchool(int32 School, float Seconds)
{
	if (Schools.IsValidIndex(School)) Schools[School].SplitLeft = Seconds;
}

bool AAquaticLifeManager::StageFish(int32 Index, FVector Location, FVector Goal)
{
	if (!Fish.IsValidIndex(Index)) return false;
	FAquaticFish& F = Fish[Index];
	FAquaticKind& K = Kinds[F.Kind];
	const int32 C = Cell(Location);
	if (C != INDEX_NONE && Navs[K.Nav].Region[C] > 0) K.Region = Navs[K.Nav].Region[C];
	if (!NearestOpen(K, Location, 600) || !NearestOpen(K, Goal, 600)) return false;
	if (F.State == EAquaticState::Hunt) EndHunt(Index);
	auto Put = [&](FAquaticSwimmer& S)
	{
		S.Pos = Location; S.Pos.Z = PreferredZ(S, Location);
		S.Target = Goal; S.Yaw = S.SteerYaw = (Goal - Location).Rotation().Yaw;
		S.YawRate = S.Climb = S.Fear = S.SteerClock = 0; S.Alarm = -1; S.Ignore = 0;
		S.bShelter = S.bUrgent = S.bDoomed = S.bRested = false;
		S.Speed = S.WantSpeed = K.Move->CruiseSpeed;
		Enter(S, EAquaticState::Wander, 20);
	};
	if (F.School != INDEX_NONE)
	{
		FAquaticSchool& Sc = Schools[F.School];
		Sc.SplitLeft = 0; Sc.SplitClock = 20; Sc.Spread = Sc.WantSpread = 1;
		for (int32 g = 0; g < Sc.Leaders.Num(); ++g) { Put(Sc.Leaders[g]); Sc.FrameYaw[g] = Sc.Leaders[g].Yaw; }
		for (int32 m : Sc.Members) if (Fish[m].Visible > 0) PlaceMember(Sc, Fish[m]);
	}
	else if (F.State != EAquaticState::Eaten && F.State != EAquaticState::Gone) Put(F);
	Upload();
	return true;
}

void AAquaticLifeManager::SetVirtualBoat(bool bEnabled, FVector Location, FVector Velocity)
{
	Boats.RemoveAll([](const FAquaticDisturbance& B) { return B.bVirtual; });
	if (!bEnabled) return;
	FAquaticDisturbance& B = Boats.AddDefaulted_GetRef();
	B.bVirtual = true; B.Pos = Location; B.Vel = Velocity;
}

void AAquaticLifeManager::DriveActor(AActor* Actor, FVector From, FVector To, float Speed)
{
	ReleaseActor();
	if (!Actor) return;
	Driven = Actor;
	DriveHome = Actor->GetActorLocation(); DriveHomeRot = Actor->GetActorRotation();
	UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(Actor->GetRootComponent());
	bDrivePhysics = Root && Root->IsSimulatingPhysics();
	if (bDrivePhysics) Root->SetSimulatePhysics(false);
	From.Z = To.Z = DriveHome.Z;
	DriveTo = To; DriveVel = (To - From).GetSafeNormal() * Speed;
	Actor->SetActorLocationAndRotation(From, DriveVel.Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
	for (FAquaticDisturbance& B : Boats) if (B.Actor == Actor) { B.Pos = From; B.Vel = DriveVel; }
}

void AAquaticLifeManager::ReleaseActor()
{
	AActor* A = Driven.Get();
	Driven.Reset();
	if (!A) return;
	A->SetActorLocationAndRotation(DriveHome, DriveHomeRot, false, nullptr, ETeleportType::TeleportPhysics);
	if (bDrivePhysics) Cast<UPrimitiveComponent>(A->GetRootComponent())->SetSimulatePhysics(true);
	for (FAquaticDisturbance& B : Boats) if (B.Actor == A) { B.Pos = DriveHome; B.Vel = FVector::ZeroVector; }
}

FVector AAquaticLifeManager::GetFrameCosts()
{
	return FVector(FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime),
		FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
}

void AAquaticLifeManager::SetFixedStep(float Fps)
{
	FApp::SetUseFixedTimeStep(Fps > 0);
	if (Fps > 0) FApp::SetFixedDeltaTime(1.0 / Fps);
}

void AAquaticLifeManager::CaptureFrame(const FString& Path)
{
	static FString Pending;
	Pending = Path;
	if (!UGameViewportClient::OnScreenshotCaptured().IsBound())
	{
		UGameViewportClient::OnScreenshotCaptured().AddLambda([](int32 W, int32 H, const TArray<FColor>& Px)
		{
			FImageUtils::SaveImageByExtension(*Pending, FImageView(Px.GetData(), W, H), 88);
		});
	}
	FScreenshotRequest::RequestScreenshot(Path, false, false);
}

FString AAquaticLifeManager::RunSelfTest(float Seconds)
{
	Rebuild();
	if (Fish.IsEmpty()) return TEXT("{\"error\":\"no fish\"}");
	TGuardValue<bool> Guard(bTesting, true);
	const float Dt = 1 / 30.f;
	const int32 N = Fish.Num();
	TArray<FVector> Prev, Anchor;
	TArray<float> PrevYaw, FearRun, Still, Stuck;
	TArray<uint32> PrevGen;
	for (const FAquaticFish& F : Fish) { Prev.Add(F.Pos); Anchor.Add(F.Pos); PrevYaw.Add(F.Yaw); PrevGen.Add(F.Generation); }
	FearRun.Init(0, N); Still.Init(0, N); Stuck.Init(0, N);
	TArray<bool> WasLive; WasLive.Init(true, N);

	int32 InSolid = 0, InCover = 0, AboveWater = 0, Jumps = 0, Snaps = 0, Stale = 0, Samples = 0, Overlaps = 0, Pairs = 0, MaxFleeing = 0;
	float MaxStep = 0, MaxTurn = 0, MaxRise = 0, MaxFear = 0, MaxStill = 0, MaxStuck = 0, MinClear = 1e9f, MaxSchoolStep = 0, MaxSchoolTurn = 0;
	float SchoolGap = 0; int32 GapN = 0;
	TSet<int32> Reacted, Sheltered, Visited;
	double Cost = 0; int32 Steps = 0;
	auto Live = [](const FAquaticFish& F) { return F.State != EAquaticState::Eaten && F.State != EAquaticState::Gone; };

	auto Run = [&](float Secs)
	{
		for (int32 s = 0; s < FMath::RoundToInt(Secs / Dt); ++s)
		{
			const double T0 = FPlatformTime::Seconds();
			Step(Dt);
			Cost += FPlatformTime::Seconds() - T0; ++Steps;
			int32 Fleeing = 0;
			for (int32 i = 0; i < N; ++i)
			{
				const FAquaticFish& F = Fish[i];
				if (F.State == EAquaticState::Hunt && !Resolve(F.Prey)) ++Stale;
				if (F.Prey.IsSet() && F.State != EAquaticState::Hunt) ++Stale;
				if (Live(F) && F.Generation == PrevGen[i] && WasLive[i])
				{
					++Samples;
					const FAquaticKind& K = Kinds[F.Kind];
					const float HalfH = F.Length * K.Species->HalfHeight;
					const FVector Fwd = FRotator(0, F.Yaw, 0).Vector() * F.Length * 0.4f;
					for (const FVector& P : { F.Pos, F.Pos + Fwd, F.Pos - Fwd })
					{
						const int32 c = Cell(P);
						if (c == INDEX_NONE || P.Z < Env->Floor[c]) { ++InSolid; break; }
						if (P.Z < Env->Cover[c]) { ++InCover; break; }
					}
					MinClear = FMath::Min(MinClear, float(F.Pos.Z) - HalfH - Env->Floor[Cell(F.Pos)]);
					if (F.Pos.Z + HalfH > Water) ++AboveWater;
					const float Move = FVector::Dist2D(F.Pos, Prev[i]);
					const float Turn = FMath::Abs(FMath::FindDeltaAngleDegrees(PrevYaw[i], F.Yaw));
					MaxRise = FMath::Max(MaxRise, float(FMath::Abs(F.Pos.Z - Prev[i].Z)));
					if (Move > 1200 * Dt) ++Jumps;
					if (Turn > 600 * Dt) ++Snaps;
					if (F.School == INDEX_NONE)
					{
						MaxStep = FMath::Max(MaxStep, Move); MaxTurn = FMath::Max(MaxTurn, Turn);
						const bool bFear = F.State == EAquaticState::Flee || F.State == EAquaticState::Hide;
						FearRun[i] = bFear ? FearRun[i] + Dt : 0;
						MaxFear = FMath::Max(MaxFear, FearRun[i]);
						Fleeing += bFear;
						if (bFear && Boats.ContainsByPredicate([](auto& B) { return B.bVirtual; })) Reacted.Add(i);
						if (F.State == EAquaticState::Hide) Sheltered.Add(i);
						if (F.State == EAquaticState::Linger) Visited.Add(i);
						if (FVector::Dist2D(F.Pos, Anchor[i]) > 100) { Anchor[i] = F.Pos; Still[i] = Stuck[i] = 0; }
						else
						{
							Still[i] += Dt; MaxStill = FMath::Max(MaxStill, Still[i]);
							// Time spent trying to travel without getting anywhere.
							if (F.WantSpeed > K.Move->CruiseSpeed * 0.5f) { Stuck[i] += Dt; MaxStuck = FMath::Max(MaxStuck, Stuck[i]); }
						}
					}
					else
					{
						MaxSchoolStep = FMath::Max(MaxSchoolStep, Move); MaxSchoolTurn = FMath::Max(MaxSchoolTurn, Turn);
						if (Steps % 30 == 0 && Fish.IsValidIndex(F.Neighbour) && Live(Fish[F.Neighbour]) && Schools[F.School].SplitLeft <= 0 && F.Fear <= 0) { SchoolGap += FVector::Dist(F.Pos, Fish[F.Neighbour].Pos); ++GapN; }
					}
				}
				else { FearRun[i] = Still[i] = Stuck[i] = 0; Anchor[i] = F.Pos; }
				Prev[i] = F.Pos; PrevYaw[i] = F.Yaw; PrevGen[i] = F.Generation; WasLive[i] = Live(F);
			}
			for (const FAquaticSchool& Sc : Schools)
			{
				const FAquaticSwimmer& L = Sc.Leaders[0];
				MaxFear = FMath::Max(MaxFear, (L.State == EAquaticState::Flee || L.State == EAquaticState::Hide) ? L.FleeTime : 0.f);
			}
			MaxFleeing = FMath::Max(MaxFleeing, Fleeing);
			if (Steps % 15 == 0)
				for (int32 a = 0; a < Individuals.Num(); ++a)
					for (int32 b = a + 1; b < Individuals.Num(); ++b)
					{
						const FAquaticFish &A = Fish[Individuals[a]], &B = Fish[Individuals[b]];
						if (!Live(A) || !Live(B) || A.Prey.Index == Individuals[b] || B.Prey.Index == Individuals[a]) continue;
						++Pairs;
						if (FVector::Dist(A.Pos, B.Pos) < (A.Length + B.Length) * 0.25f) ++Overlaps;
					}
		}
	};

	// 1. Undisturbed life.
	Run(Seconds);
	const FAquaticStats Natural = GetStats();
	const int32 NaturalReacted = Reacted.Num();

	// 2. A boat crosses each group in turn.
	int32 BoatPasses = 0, FarDisturbed = 0, LeftFleeing = 0, SchoolsScattered = 0;
	TArray<FVector> Crossings;
	for (int32 k = 0; k < Kinds.Num() && Crossings.Num() < 4; ++k)
	{
		FVector C(Kinds[k].Center, Water);
		for (int32 i : Individuals) if (Fish[i].Kind == k && Live(Fish[i])) { C = Fish[i].Pos; break; }
		for (const FAquaticSchool& Sc : Schools) if (Sc.Leaders[0].Kind == k) { C = Sc.Leaders[0].Pos; break; }
		if (Crossings.ContainsByPredicate([&](const FVector& O) { return FVector::Dist2D(O, C) < 2500; })) continue;
		Crossings.Add(C);
	}
	for (const FVector& C : Crossings)
	{
		Run(16);
		TArray<int32> Far;
		for (int32 i : Individuals) if (FMath::Abs(Fish[i].Pos.Y - C.Y) > 2200) Far.Add(i);
		SetVirtualBoat(true, FVector(C.X - 2000, C.Y, Water), FVector(400, 0, 0));
		TSet<int32> Scattered;
		for (int32 t = 0; t < 20; ++t)
		{
			Run(0.5f);
			for (int32 i : Far) if (Fish[i].bThreat && Fish[i].Threat.Z == Water) ++FarDisturbed;
			for (int32 s = 0; s < Schools.Num(); ++s) if (Schools[s].Leaders[0].Fear > 0) Scattered.Add(s);
		}
		SchoolsScattered += Scattered.Num();
		SetVirtualBoat(false, FVector::ZeroVector, FVector::ZeroVector);
		Run(8);
		if (ActiveHunts == 0) LeftFleeing += GetStats().Fleeing;
		++BoatPasses;
	}

	// 3. Forced hunts, including prey removed mid-chase.
	int32 Forced = 0, ForcedCaught = 0, Aborted = 0, DoubleEat = 0;
	for (int32 Round = 0; Round < 6; ++Round)
		for (int32 p : Predators)
		{
			Run(3);
			const int32 Before = Stats.Catches;
			const int32 Prey = ForceHunt(p, -1, true);
			if (Prey < 0) continue;
			if (Round == 0)
			{
				Run(0.5f);
				if (Fish[p].State == EAquaticState::Hunt)
				{
					RemovePrey(Prey);
					if (RemovePrey(Prey)) ++DoubleEat;
					Run(0.1f);
					if (Fish[p].State != EAquaticState::Hunt && !Fish[p].Prey.IsSet()) ++Aborted;
				}
				continue;
			}
			++Forced;
			for (int32 t = 0; t < 40 && Fish[p].State == EAquaticState::Hunt; ++t) Run(0.5f);
			if (Stats.Catches > Before)
			{
				++ForcedCaught;
				if (RemovePrey(Prey)) ++DoubleEat;
			}
		}
	Run(Population->RespawnDelay + 2);

	FString Out = FString::Printf(TEXT("{\"simulated_seconds\":%.0f,\"individuals\":%d,\"school_fish\":%d,\"samples\":%d,")
		TEXT("\"in_solid\":%d,\"in_cover\":%d,\"above_water\":%d,\"min_floor_clearance_cm\":%.1f,")
		TEXT("\"jumps\":%d,\"snaps\":%d,\"max_step_cm\":%.1f,\"max_turn_deg\":%.1f,\"max_rise_cm\":%.1f,\"max_school_step_cm\":%.1f,\"max_school_turn_deg\":%.1f,")
		TEXT("\"longest_fear_s\":%.1f,\"longest_still_s\":%.1f,\"longest_blocked_s\":%.1f,\"unstuck\":%d,\"overlap_fraction\":%.5f,\"mean_school_gap_cm\":%.1f,")
		TEXT("\"natural_hunts\":%d,\"natural_catches\":%d,\"natural_escapes\":%d,")
		TEXT("\"boat_passes\":%d,\"reacted\":%d,\"max_fleeing_at_once\":%d,\"schools_scattered\":%d,\"far_disturbed\":%d,\"left_fleeing\":%d,")
		TEXT("\"sheltered\":%d,\"visited_features\":%d,\"forced_hunts\":%d,\"forced_catches\":%d,\"aborted_cleanly\":%d,\"double_eaten\":%d,\"stale_targets\":%d,")
		TEXT("\"respawns\":%d,\"step_ms\":%.4f}"),
		Clock, Stats.Individuals, Stats.SchoolFish, Samples, InSolid, InCover, AboveWater, MinClear,
		Jumps, Snaps, MaxStep, MaxTurn, MaxRise, MaxSchoolStep, MaxSchoolTurn,
		MaxFear, MaxStill, MaxStuck, Stats.Unstuck, Pairs ? float(Overlaps) / Pairs : 0.f, GapN ? SchoolGap / GapN : 0.f,
		Natural.Hunts, Natural.Catches, Natural.Escapes,
		BoatPasses, Reacted.Num() - NaturalReacted, MaxFleeing, SchoolsScattered, FarDisturbed, LeftFleeing,
		Sheltered.Num(), Visited.Num(), Forced, ForcedCaught, Aborted, DoubleEat, Stale, Stats.Respawns, Cost * 1000 / FMath::Max(Steps, 1));
	Rebuild();
	return Out;
}

FString AAquaticLifeManager::RunFallbackTest(float Seconds)
{
	TObjectPtr<UAquaticEnvironment> Baked = Environment;
	Environment = nullptr;
	const FString Out = RunSelfTest(Seconds);
	Environment = Baked;
	Rebuild();
	return Out;
}
