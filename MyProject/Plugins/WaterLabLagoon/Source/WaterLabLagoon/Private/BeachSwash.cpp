#include "BeachSwash.h"

#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "LagoonSurface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Parse.h"
#include "TextureResource.h"

namespace BeachSwashLocal
{
    constexpr float CellCm = 10.f;
    constexpr float MinXCm = -1600.f;
    constexpr float MaxXCm = 400.f;
    constexpr float MinYCm = -3650.f;
    constexpr float MaxYCm = -2080.f;
    constexpr float WetFadeCm = 28.f;
    constexpr float ShoreXM = -5.2f;
    constexpr float BeachSlope = 0.090f;
    constexpr float ToeXM = ShoreXM - 1.2f;
    constexpr float SpeedRef = 22.f;
    constexpr int32 LineSmooth = 2;
    constexpr int32 TargetSmooth = 3;

    float SmoothStep(float Low, float High, float Value)
    {
        if (High == Low)
        {
            return Value < Low ? 0.f : 1.f;
        }
        const float T = FMath::Clamp((Value - Low) / (High - Low), 0.f, 1.f);
        return T * T * (3.f - 2.f * T);
    }

    float Lerp(float A, float B, float T)
    {
        return A + (B - A) * T;
    }

    float Percentile(TArray<float> Values, float Pct)
    {
        if (Values.Num() == 0)
        {
            return 0.f;
        }
        Values.Sort();
        const float Rank = float(Values.Num() - 1) * FMath::Clamp(Pct, 0.f, 1.f);
        const int32 Low = FMath::Clamp(FMath::FloorToInt(Rank), 0, Values.Num() - 1);
        const int32 High = FMath::Min(Low + 1, Values.Num() - 1);
        return Lerp(Values[Low], Values[High], Rank - float(Low));
    }

    struct FSwashUpload
    {
        FUpdateTextureRegion2D Region;
        TArray<FFloat16Color> Bytes;
    };
}
using namespace BeachSwashLocal;

ABeachSwash::ABeachSwash()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("SwashRoot")));
}

void ABeachSwash::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    if (!IsRunningCommandlet())
    {
        BindMaterials();
        ResetSwash();
        StepSwash(0.f);
    }
}

void ABeachSwash::BeginPlay()
{
    Super::BeginPlay();
    if (IsValid(Water))
    {
        AddTickPrerequisiteActor(Water);
    }
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(), TEXT("SwashHideSheet"))
        || FParse::Param(FCommandLine::Get(), TEXT("WashHide")))
    {
        SheetAmount = 0.f;
    }
    if (FParse::Param(FCommandLine::Get(), TEXT("SwashHideWet")))
    {
        WetAmount = 0.f;
    }
#endif
    BindMaterials();
    ResetSwash();
    StepSwash(0.f);
}

void ABeachSwash::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    StepSwash(DeltaSeconds);
}

void ABeachSwash::BindMaterials()
{
    SheetMID = nullptr;
    SandMID = nullptr;
    BoundMeshes = 0;
    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }
    if (IsValid(Water))
    {
        TInlineComponentArray<UPrimitiveComponent*> WaterPrimitives(Water);
        for (UPrimitiveComponent* Primitive : WaterPrimitives)
        {
            if (Primitive && Primitive->bRenderCustomDepth)
            {
                Primitive->SetRenderCustomDepth(false);
            }
        }
    }
    for (TActorIterator<AActor> It(World); It; ++It)
    {
        TArray<UStaticMeshComponent*> Meshes;
        It->GetComponents<UStaticMeshComponent>(Meshes);
        for (UStaticMeshComponent* Mesh : Meshes)
        {
            UMaterialInterface* Current = Mesh->GetMaterial(0);
            if (!Current)
            {
                continue;
            }
            const bool bSheet = SheetMaterial &&
                (Current == SheetMaterial || Current->GetMaterial() == SheetMaterial->GetMaterial());
            const bool bSand = SandMaterial &&
                (Current == SandMaterial || Current->GetMaterial() == SandMaterial->GetMaterial());
            if (!bSheet && !bSand)
            {
                continue;
            }
            UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Current);
            if (!MID)
            {
                MID = Mesh->CreateDynamicMaterialInstance(0, bSheet ? SheetMaterial.Get() : SandMaterial.Get());
            }
            if (!MID)
            {
                continue;
            }
            if (bSheet)
            {
                SheetMID = MID;
            }
            else
            {
                SandMID = MID;
            }
            ++BoundMeshes;
        }
    }
}

void ABeachSwash::EnsureResources()
{
    Width = FMath::RoundToInt((MaxXCm - MinXCm) / CellCm);
    Height = FMath::RoundToInt((MaxYCm - MinYCm) / CellCm);
    const int32 Count = Width * Height;
    if (LineM.Num() != Height)
    {
        LineM.SetNumZeroed(Height);
        FrontM.SetNumZeroed(Height);
        bHasState = false;
    }
    if (Wetness.Num() != Count)
    {
        Wetness.SetNumZeroed(Count);
    }
    Pixels.SetNumUninitialized(Count);
    if (StateTexture && (StateTexture->GetSizeX() != Width || StateTexture->GetSizeY() != Height))
    {
        if (bTextureRooted)
        {
            StateTexture->RemoveFromRoot();
            bTextureRooted = false;
        }
        StateTexture = nullptr;
    }
    if (!StateTexture)
    {
        StateTexture = UTexture2D::CreateTransient(Width, Height, PF_FloatRGBA, TEXT("BeachSwashState"));
        if (StateTexture)
        {
            StateTexture->SRGB = false;
            StateTexture->Filter = TF_Bilinear;
            StateTexture->AddressX = TA_Clamp;
            StateTexture->AddressY = TA_Clamp;
            StateTexture->CompressionSettings = TC_HDR;
            StateTexture->NeverStream = true;
            StateTexture->AddToRoot();
            bTextureRooted = true;
            StateTexture->UpdateResource();
        }
    }
}

void ABeachSwash::PackWaves()
{
    if (!IsValid(Water))
    {
        return;
    }
    static const FLabWaveProfile Original;
    const FLabWaveProfile& Profile = Water->bUseOriginalProfile ? Original : Water->Profile;
    const FLabWave* Waves[] = {&Profile.Swell, &Profile.Secondary, &Profile.CrossWave, &Profile.Chop};
    Harmonic = Water->Shape == ELagoonShape::Sharpened ? FMath::Clamp(Water->CrestHarmonic, 0.f, .24f) : 0.f;
    float Total = 0.f;
    float Steepness = 0.f;
    for (int32 I = 0; I < 4; ++I)
    {
        const FLabWave& Wave = *Waves[I];
        const float Amp = FMath::Max(Wave.AmplitudeCm, 0.f);
        const float K = 2.f * UE_PI / (100.f * FMath::Max(1.f, Wave.WavelengthM));
        const float Direction = FMath::DegreesToRadians(Wave.DirectionDegrees);
        Omega[I] = 2.f * UE_PI / FMath::Max(.2f, Wave.PeriodSeconds);
        const double Angle = FMath::DegreesToRadians(double(Wave.PhaseDegrees))
            - Omega[I] * Water->SimulationSeconds;
        Packed[I] = FLinearColor(K * FMath::Cos(Direction), K * FMath::Sin(Direction), Amp,
            float(FMath::Fmod(Angle, 2.0 * UE_DOUBLE_PI)));
        Total += Amp;
        Steepness += Amp * K;
    }
    const float Scale = FMath::Clamp(Water->AmplitudeScale, 0.f,
        55.f / FMath::Max(.001f, Total * (1.f + Harmonic)));
    const float Limit = FMath::Min(55.f / FMath::Max(.001f, Total * Scale),
        .4f / FMath::Max(.0001f, Steepness * Scale));
    Ratio = Water->Shape == ELagoonShape::Gerstner
        ? FMath::Clamp(Water->HorizontalRatio, 0.f, FMath::Min(3.f, Limit)) : 0.f;
    for (int32 I = 0; I < 4; ++I)
    {
        Packed[I].B *= Scale;
    }
    Origin = Water->GetActorLocation();
    Yaw = float(Water->GetActorRotation().Yaw);
}

bool ABeachSwash::Solve(float WorldXCm, float WorldYCm, float& OutHeightCm, float& OutSpeed) const
{
    const float Rad = FMath::DegreesToRadians(-Yaw);
    const float Cy = FMath::Cos(Rad);
    const float Sy = FMath::Sin(Rad);
    const float Dx = WorldXCm - float(Origin.X);
    const float Dy = WorldYCm - float(Origin.Y);
    const FVector2D Target(Dx * Cy - Dy * Sy, Dx * Sy + Dy * Cy);
    if (Target.GetAbsMax() > 5055.f)
    {
        return false;
    }
    FVector2D U = Target;
    float HeightCm = 0.f;
    float Speed = 0.f;
    for (int32 Iter = 0; Iter < 6; ++Iter)
    {
        HeightCm = 0.f;
        Speed = 0.f;
        FVector2D Grad = FVector2D::ZeroVector;
        FVector2D Offset = FVector2D::ZeroVector;
        FVector2D Drift = FVector2D::ZeroVector;
        float XX = 1.f, XY = 0.f, YY = 1.f;
        for (int32 I = 0; I < 4; ++I)
        {
            const FVector2D K(Packed[I].R, Packed[I].G);
            float S, C;
            FMath::SinCos(&S, &C, float(K.X * U.X + K.Y * U.Y) + Packed[I].A);
            const float Amp = Packed[I].B;
            const float Dz = Amp * C * (1.f + 4.f * Harmonic * S);
            HeightCm += Amp * (S + Harmonic * (2.f * S * S - 1.f));
            Grad += K * Dz;
            Speed -= Omega[I] * Dz;
            if (Ratio > 0.f)
            {
                const float Scale = Ratio * Amp * FMath::InvSqrt(FMath::Max(float(K.SizeSquared()), 1.e-20f));
                const FVector2D B = K * Scale;
                Offset += B * C;
                Drift += B * (Omega[I] * S);
                XX -= B.X * float(K.X) * S;
                XY -= B.X * float(K.Y) * S;
                YY -= B.Y * float(K.Y) * S;
            }
        }
        const FVector2D Residual = U + Offset - Target;
        if (Residual.SizeSquared() <= 1.e-8f)
        {
            const float Det = FMath::Max(XX * YY - XY * XY, 1.e-8f);
            const FVector2D G((YY * Grad.X - XY * Grad.Y) / Det, (XX * Grad.Y - XY * Grad.X) / Det);
            Speed -= float(G | Drift);
            OutHeightCm = float(Origin.Z) + HeightCm;
            OutSpeed = Speed;
            return true;
        }
        const float Det = FMath::Max(XX * YY - XY * XY, 1.e-8f);
        U -= FVector2D((YY * Residual.X - XY * Residual.Y) / Det, (XX * Residual.Y - XY * Residual.X) / Det);
    }
    OutHeightCm = float(Origin.Z) + HeightCm;
    OutSpeed = Speed;
    return false;
}

float ABeachSwash::TerrainHeightCm(float XM, float YM) const
{
    float Z = -3.55f - 0.015f * FMath::Max(-XM - 28.f, 0.f);
    const float BeachW = SmoothStep(-15.5f, -20.5f, YM);
    if (BeachW > 0.f)
    {
        const float BeachZ = FMath::Clamp(BeachSlope * (XM - ShoreXM), -3.4f, 2.05f);
        Z = Lerp(Z, BeachZ, BeachW);
    }
    return FMath::Clamp(Z, -8.f, 3.6f) * 100.f;
}

float ABeachSwash::FirstCrossingM(float YM, float HintM) const
{
    auto DepthAt = [this, YM](float XM)
    {
        float HeightCm = 0.f;
        float Speed = 0.f;
        Solve(XM * 100.f, YM * 100.f, HeightCm, Speed);
        return HeightCm - TerrainHeightCm(XM, YM);
    };

    const float X0 = MinXCm * 0.01f;
    const float X1 = MaxXCm * 0.01f;
    float Start = FMath::Clamp(HintM - 0.80f, X0, X1);
    if (DepthAt(Start) < 0.f)
    {
        Start = X0;
    }
    float PrevX = Start;
    float PrevD = DepthAt(PrevX);
    for (float X = Start + 0.04f; X <= X1 + 1.e-4f; X += 0.04f)
    {
        const float Depth = DepthAt(X);
        if (PrevD >= 0.f && Depth < 0.f)
        {
            const float T = PrevD / (PrevD - Depth);
            return PrevX + T * (X - PrevX);
        }
        PrevX = X;
        PrevD = Depth;
    }
    return PrevD >= 0.f ? X1 : X0;
}

void ABeachSwash::Smooth(TArray<float>& Values, int32 Radius) const
{
    if (Radius <= 0 || Values.Num() == 0)
    {
        return;
    }
    TArray<float> Next = Values;
    for (int32 I = 0; I < Values.Num(); ++I)
    {
        float Acc = 0.f;
        float Weight = 0.f;
        for (int32 K = -Radius; K <= Radius; ++K)
        {
            const int32 J = FMath::Clamp(I + K, 0, Values.Num() - 1);
            const float W = float(Radius + 1 - FMath::Abs(K));
            Acc += Values[J] * W;
            Weight += W;
        }
        Next[I] = Acc / Weight;
    }
    Values = MoveTemp(Next);
}

void ABeachSwash::ResetSwash()
{
    EnsureResources();
    PackWaves();
    for (int32 J = 0; J < Height; ++J)
    {
        const float YM = (MinYCm + (float(J) + 0.5f) * CellCm) * 0.01f;
        LineM[J] = FirstCrossingM(YM, ShoreXM);
        FrontM[J] = LineM[J];
    }
    LeadM = Percentile(LineM, 0.70f);
    for (int32 J = 0; J < Height; ++J)
    {
        FrontM[J] = LeadM;
    }
    for (float& Wet : Wetness)
    {
        Wet = 0.f;
    }
    bHasState = true;
}

void ABeachSwash::Integrate(float DeltaSeconds)
{
    const float Dt = FMath::Clamp(DeltaSeconds, 0.f, 0.05f);
    TArray<float> Target;
    Target.SetNumUninitialized(Height);
    TArray<float> NewLine;
    NewLine.SetNumUninitialized(Height);
    for (int32 J = 0; J < Height; ++J)
    {
        const float YM = (MinYCm + (float(J) + 0.5f) * CellCm) * 0.01f;
        const float Hint = bHasState ? LineM[J] : ShoreXM;
        NewLine[J] = FirstCrossingM(YM, Hint);
        float HeightCm = 0.f;
        float Speed = 0.f;
        Solve(ToeXM * 100.f, YM * 100.f, HeightCm, Speed);
        const float Eq = ShoreXM + (HeightCm * 0.01f) / BeachSlope;
        const float Extra = RunupMetres * FMath::Clamp(Speed / SpeedRef, 0.f, 1.f);
        Target[J] = FMath::Max(NewLine[J], Eq) + Extra;
    }
    Smooth(NewLine, LineSmooth);
    Smooth(Target, TargetSmooth);
    if (!bHasState)
    {
        LineM = NewLine;
        LeadM = Percentile(Target, 0.70f);
        bHasState = true;
    }
    for (int32 J = 0; J < Height; ++J)
    {
        LineM[J] = FMath::Clamp(NewLine[J], MinXCm * 0.01f, MaxXCm * 0.01f);
    }
    const float TargetLead = Percentile(Target, 0.70f);
    if (Dt > 0.f)
    {
        if (TargetLead > LeadM)
        {
            LeadM = FMath::Min(TargetLead, LeadM + AdvanceMetresPerSec * Dt);
        }
        else
        {
            LeadM = FMath::Max(TargetLead, LeadM - DrainMetresPerSec * Dt);
        }
    }
    LeadM = FMath::Clamp(LeadM, MinXCm * 0.01f, MaxXCm * 0.01f);
    for (int32 J = 0; J < Height; ++J)
    {
        FrontM[J] = LeadM;
    }

    const float Dry = Dt > 0.f ? FMath::Exp(-Dt / FMath::Max(DryTauSeconds, 0.2f)) : 1.f;
    const float FrontCm = LeadM * 100.f;
    for (int32 J = 0; J < Height; ++J)
    {
        const float LineCm = LineM[J] * 100.f;
        for (int32 I = 0; I < Width; ++I)
        {
            const int32 Index = J * Width + I;
            const float XCm = MinXCm + (float(I) + 0.5f) * CellCm;
            if (XCm <= FrontCm)
            {
                Wetness[Index] = 1.f;
            }
            else if (XCm <= FrontCm + WetFadeCm)
            {
                const float Edge = 1.f - (XCm - FrontCm) / WetFadeCm;
                Wetness[Index] = FMath::Max(Wetness[Index] * Dry, Edge);
            }
            else if (XCm < LineCm - 25.f)
            {
                Wetness[Index] = 1.f;
            }
            else
            {
                Wetness[Index] *= Dry;
            }
        }
    }
}

void ABeachSwash::UploadState()
{
    if (!StateTexture)
    {
        return;
    }
    for (int32 J = 0; J < Height; ++J)
    {
        const float LineCm = LineM[J] * 100.f;
        const float FrontCm = LeadM * 100.f;
        for (int32 I = 0; I < Width; ++I)
        {
            const int32 Index = J * Width + I;
            Pixels[Index] = FLinearColor(FrontCm, LineCm, Wetness[Index], 1.f);
        }
    }
    FSwashUpload* Payload = new FSwashUpload();
    Payload->Region = FUpdateTextureRegion2D(0, 0, 0, 0, Width, Height);
    Payload->Bytes = Pixels;
    StateTexture->UpdateTextureRegions(0, 1, &Payload->Region, Width * sizeof(FFloat16Color),
        sizeof(FFloat16Color), reinterpret_cast<uint8*>(Payload->Bytes.GetData()),
        [Payload](uint8*, const FUpdateTextureRegion2D*)
        {
            delete Payload;
        });
}

void ABeachSwash::PublishMaterials()
{
    const FLinearColor Rect(MinXCm, MinYCm, 1.f / (MaxXCm - MinXCm), 1.f / (MaxYCm - MinYCm));
    auto Bind = [&](UMaterialInstanceDynamic* MID)
    {
        if (!MID)
        {
            return;
        }
        for (int32 I = 0; I < 4; ++I)
        {
            static const FName Slots[] = {TEXT("Swell"), TEXT("Secondary"), TEXT("CrossWave"), TEXT("Chop")};
            MID->SetVectorParameterValue(Slots[I], Packed[I]);
        }
        MID->SetVectorParameterValue(TEXT("WaveShape"), FLinearColor(Ratio, Harmonic, 0.f, 0.f));
        MID->SetVectorParameterValue(TEXT("WaveOmega"), FLinearColor(Omega[0], Omega[1], Omega[2], Omega[3]));
        MID->SetVectorParameterValue(TEXT("WaterOrigin"),
            FLinearColor(float(Origin.X), float(Origin.Y), float(Origin.Z), Yaw));
        MID->SetVectorParameterValue(TEXT("SwashRect"), Rect);
        if (StateTexture)
        {
            MID->SetTextureParameterValue(TEXT("SwashState"), StateTexture);
        }
        if (IsValid(Water))
        {
            MID->SetScalarParameterValue(TEXT("SurfaceSeconds"), float(Water->SimulationSeconds));
        }
    };
    Bind(SheetMID);
    Bind(SandMID);
    if (SheetMID)
    {
        SheetMID->SetScalarParameterValue(TEXT("SheetAmount"), SheetAmount);
    }
    if (SandMID)
    {
        SandMID->SetScalarParameterValue(TEXT("WetAmount"), WetAmount);
    }
}

void ABeachSwash::StepSwash(float DeltaSeconds)
{
    const double Start = FPlatformTime::Seconds();
    if (!SheetMID || !SandMID)
    {
        BindMaterials();
    }
    EnsureResources();
    PackWaves();
    if (!bHasState)
    {
        ResetSwash();
    }
    Integrate(DeltaSeconds);
    UploadState();
    PublishMaterials();
    SwashUpdateMs = float((FPlatformTime::Seconds() - Start) * 1000.0);
}

void ABeachSwash::BeginDestroy()
{
    if (StateTexture && bTextureRooted)
    {
        StateTexture->RemoveFromRoot();
        StateTexture = nullptr;
        bTextureRooted = false;
    }
    Super::BeginDestroy();
}
