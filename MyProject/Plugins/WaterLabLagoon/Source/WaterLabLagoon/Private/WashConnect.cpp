#include "WashConnect.h"
#include "WashConnectDrain.h"

#include "Async/Async.h"
#include "Async/ParallelFor.h"
#include "Engine/Texture2D.h"
#include "LagoonSurface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Parse.h"
#include "TextureResource.h"

namespace WashConnectLocal
{
    constexpr float CellCm = 10.f;
    constexpr float MinXCm = 0.f;
    constexpr float MinYCm = -5200.f;
    constexpr float MaxXCm = 2200.f;
    constexpr float MaxYCm = 5200.f;
    constexpr float ShoreFilmCm = 16.f;
    constexpr float RunupCm = 4.f;
    constexpr float EdgeSoftCm = 7.f;
    constexpr float EdgeNoiseCm = 1.6f;
    constexpr float SheetOn = 0.08f;
    constexpr float SheetHold = 0.04f;
    constexpr float TemporalTau = 0.12f;
    constexpr float SkipDryTerrainCm = 70.f;
    constexpr float SkipWetTerrainCm = -70.f;
    constexpr int32 HoleOpenSlack = 1;
    constexpr int32 HoleOpenPasses = 16;
    constexpr int32 HoleDilateCells = 2;
    constexpr int32 PocketCloseCells = 4;
    constexpr int32 PocketBreakCells = 8;
    constexpr int32 PocketMinArea = 180;
    constexpr float ConnectHz = 30.f;
    constexpr int32 BlurRadius = 2;

    float Smooth(float Low, float High, float Value)
    {
        const float T = FMath::Clamp((Value - Low) / (High - Low), 0.f, 1.f);
        return T * T * (3.f - 2.f * T);
    }

    float ShoreY(float Y)
    {
        return 11.f + 2.6f * FMath::Sin(0.29f * Y) + 1.2f * FMath::Sin(0.62f * Y);
    }

    float TerrainCm(float XM, float YM)
    {
        const float D = 11.f - XM + (ShoreY(YM) - 11.f) * Smooth(-17.f, 1.f, XM);
        const float Bank = 0.64f * FMath::Exp(-((XM - 3.f) * (XM - 3.f) + (YM - 8.f) * (YM - 8.f)) / 25.f);
        const float Slope = -0.16f * D - 0.038f * FMath::Square(FMath::Max(0.f, D - 12.f));
        const float HeightM = FMath::Clamp(Slope + Bank + 0.07f * FMath::Sin(2.f * XM + 0.8f * YM), -16.f, 3.8f);
        return HeightM * 100.f;
    }

    void SolveKeepLast(const FLinearColor Packed[4], const float Omega[4], float Harmonic, float Ratio,
                       const FVector& Origin, float Yaw, float WorldX, float WorldY,
                       float& OutHeight, float& OutSpeed)
    {
        const float Rad = FMath::DegreesToRadians(-Yaw);
        const float Cy = FMath::Cos(Rad);
        const float Sy = FMath::Sin(Rad);
        const float Dx = WorldX - float(Origin.X);
        const float Dy = WorldY - float(Origin.Y);
        const FVector2D Target(Dx * Cy - Dy * Sy, Dx * Sy + Dy * Cy);
        FVector2D U = Target;
        float Height = 0.f;
        float Speed = 0.f;
        for (int32 Iter = 0; Iter < 6; ++Iter)
        {
            Height = 0.f;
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
                Height += Amp * (S + Harmonic * (2.f * S * S - 1.f));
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
            const float Det = FMath::Max(XX * YY - XY * XY, 1.e-8f);
            if (Residual.SizeSquared() <= 1.e-8f)
            {
                const FVector2D G((YY * Grad.X - XY * Grad.Y) / Det, (XX * Grad.Y - XY * Grad.X) / Det);
                Speed -= float(G | Drift);
                break;
            }
            U -= FVector2D((YY * Residual.X - XY * Residual.Y) / Det, (XX * Residual.Y - XY * Residual.X) / Det);
        }
        OutHeight = float(Origin.Z) + Height;
        OutSpeed = Speed;
    }

    struct FWashConnectUpload
    {
        FUpdateTextureRegion2D Region;
        TArray<uint8> Bytes;
    };
}
using namespace WashConnectLocal;

FWashConnect::~FWashConnect()
{
    WaitForDrain();
    if (Texture && bTextureRooted)
    {
        Texture->RemoveFromRoot();
        Texture = nullptr;
        bTextureRooted = false;
    }
}

void FWashConnect::WaitForDrain()
{
    if (bDrainInFlight && DrainFuture.IsValid())
    {
        DrainFuture.Wait();
        bDrainInFlight = false;
    }
}

void FWashConnect::EnsureResources()
{
    Width = FMath::RoundToInt((MaxXCm - MinXCm) / CellCm);
    Height = FMath::RoundToInt((MaxYCm - MinYCm) / CellCm);
    const int32 Count = Width * Height;
    Cover.SetNumUninitialized(Count);
    Depth.SetNumUninitialized(Count);
    Speed.SetNumUninitialized(Count);
    Film.SetNumUninitialized(Count);
    Sheet.SetNumUninitialized(Count);
    Lagoon.SetNumUninitialized(Count);
    Connected.SetNumUninitialized(Count);
    Blocked.SetNumUninitialized(Count);
    Dist.SetNumUninitialized(Count);
    HoleId.SetNumUninitialized(Count);
    OpenDry.SetNumUninitialized(Count);
    Blur.SetNumUninitialized(Count);
    Display.SetNumZeroed(Count);
    if (!Texture)
    {
        Texture = UTexture2D::CreateTransient(Width, Height, PF_G8, TEXT("WashConnectMask"));
        if (Texture)
        {
            Texture->SRGB = false;
            Texture->Filter = TF_Bilinear;
            Texture->AddressX = TA_Clamp;
            Texture->AddressY = TA_Clamp;
            Texture->CompressionSettings = TC_Grayscale;
            Texture->NeverStream = true;
            Texture->AddToRoot();
            bTextureRooted = true;
            Texture->UpdateResource();
        }
    }
}

void FWashConnect::Bind(UMaterialInstanceDynamic& Dest, bool bEnabled) const
{
    Dest.SetScalarParameterValue(TEXT("ConnectAmount"), bEnabled ? 1.f : 0.f);
    Dest.SetVectorParameterValue(TEXT("ConnectRect"),
        FLinearColor(MinXCm, MinYCm, 1.f / (MaxXCm - MinXCm), 1.f / (MaxYCm - MinYCm)));
    if (Texture)
    {
        Dest.SetTextureParameterValue(TEXT("ConnectMask"), Texture);
    }
}

void FWashConnect::BuildLagoon()
{
    const int32 Count = Width * Height;
    TArray<int32> Queue;
    Queue.Reserve(Count / 4);
    FMemory::Memzero(Lagoon.GetData(), Count);

    // Main lagoon is DepthNow >= 0 connected to the seaward grid edge.
    // Isolated wet puddles are not lagoon seeds.
    for (int32 J = 0; J < Height; ++J)
    {
        const int32 Index = J * Width;
        if (Depth[Index] >= 0.f)
        {
            Lagoon[Index] = 1;
            Queue.Add(Index);
        }
    }
    for (int32 Head = 0; Head < Queue.Num(); ++Head)
    {
        const int32 Index = Queue[Head];
        const int32 I = Index % Width;
        const int32 J = Index / Width;
        for (int32 DJ = -1; DJ <= 1; ++DJ)
        {
            for (int32 DI = -1; DI <= 1; ++DI)
            {
                if (DI == 0 && DJ == 0)
                {
                    continue;
                }
                const int32 NI = I + DI;
                const int32 NJ = J + DJ;
                if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                {
                    continue;
                }
                const int32 Next = NJ * Width + NI;
                if (!Lagoon[Next] && Depth[Next] >= 0.f)
                {
                    Lagoon[Next] = 1;
                    Queue.Add(Next);
                }
            }
        }
    }
}

void FWashConnect::FloodMask(const TArray<uint8>& Walkable, TArray<uint8>& OutMask, TArray<int32>& OutDist)
{
    const int32 Count = Width * Height;
    TArray<int32> Queue;
    Queue.Reserve(Count / 8);
    FMemory::Memzero(OutMask.GetData(), Count);
    for (int32 Index = 0; Index < Count; ++Index)
    {
        OutDist[Index] = -1;
        if (Lagoon[Index])
        {
            OutMask[Index] = 1;
            OutDist[Index] = 0;
            Queue.Add(Index);
        }
    }

    // Flood inland from the main lagoon through neighbouring walkable cells.
    // Seaward is the local path back to that lagoon, not a fixed -X axis.
    for (int32 Head = 0; Head < Queue.Num(); ++Head)
    {
        const int32 Index = Queue[Head];
        const int32 I = Index % Width;
        const int32 J = Index / Width;
        for (int32 DJ = -1; DJ <= 1; ++DJ)
        {
            for (int32 DI = -1; DI <= 1; ++DI)
            {
                if (DI == 0 && DJ == 0)
                {
                    continue;
                }
                const int32 NI = I + DI;
                const int32 NJ = J + DJ;
                if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                {
                    continue;
                }
                const int32 Next = NJ * Width + NI;
                if (OutMask[Next] || Blocked[Next])
                {
                    continue;
                }
                if (Walkable[Next] || Lagoon[Next])
                {
                    OutMask[Next] = 1;
                    OutDist[Next] = OutDist[Index] + 1;
                    Queue.Add(Next);
                }
            }
        }
    }
}

void FWashConnect::FloodConnected()
{
    const int32 Count = Width * Height;
    TArray<uint8> Walkable;
    Walkable.SetNumUninitialized(Count);
    for (int32 Index = 0; Index < Count; ++Index)
    {
        const float Need = (bHasDisplay && Display[Index] > 32) ? SheetHold : SheetOn;
        Walkable[Index] = (Sheet[Index] >= Need || Lagoon[Index]) ? 1 : 0;
    }
    FloodMask(Walkable, Connected, Dist);
}

void FWashConnect::OpenEnclosedHoles()
{
    const int32 Count = Width * Height;
    TArray<int32> Queue;
    Queue.Reserve(Count / 8);
    TArray<int32> HoleMinDist;

    for (int32 Pass = 0; Pass < HoleOpenPasses; ++Pass)
    {
        // Dry connectivity uses 4-neighbours so an 8-connected wash ring
        // cannot leak through a diagonal corner.
        FMemory::Memzero(OpenDry.GetData(), Count);
        Queue.Reset();
        auto TryOpen = [&](int32 Index)
        {
            if (!Connected[Index] && !OpenDry[Index])
            {
                OpenDry[Index] = 1;
                Queue.Add(Index);
            }
        };
        for (int32 I = 0; I < Width; ++I)
        {
            TryOpen(I);
            TryOpen((Height - 1) * Width + I);
        }
        for (int32 J = 0; J < Height; ++J)
        {
            TryOpen(J * Width);
            TryOpen(J * Width + Width - 1);
        }
        for (int32 Head = 0; Head < Queue.Num(); ++Head)
        {
            const int32 Index = Queue[Head];
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            const int32 Neighbours[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
            for (const int32* Step : Neighbours)
            {
                const int32 NI = I + Step[0];
                const int32 NJ = J + Step[1];
                if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                {
                    continue;
                }
                TryOpen(NJ * Width + NI);
            }
        }

        for (int32 Index = 0; Index < Count; ++Index)
        {
            HoleId[Index] = -1;
        }
        HoleMinDist.Reset();
        int32 HoleCount = 0;
        for (int32 Seed = 0; Seed < Count; ++Seed)
        {
            if (Connected[Seed] || OpenDry[Seed] || HoleId[Seed] >= 0)
            {
                continue;
            }
            const int32 Id = HoleCount++;
            HoleMinDist.Add(MAX_int32);
            HoleId[Seed] = Id;
            Queue.Reset();
            Queue.Add(Seed);
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Width;
                const int32 J = Index / Width;
                const int32 Neighbours[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Step : Neighbours)
                {
                    const int32 NI = I + Step[0];
                    const int32 NJ = J + Step[1];
                    if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                    {
                        continue;
                    }
                    const int32 Next = NJ * Width + NI;
                    if (!Connected[Next] && !OpenDry[Next] && HoleId[Next] < 0)
                    {
                        HoleId[Next] = Id;
                        Queue.Add(Next);
                    }
                }
            }
        }
        if (HoleCount == 0)
        {
            return;
        }

        for (int32 Index = 0; Index < Count; ++Index)
        {
            if (!Connected[Index] || Dist[Index] < 0)
            {
                continue;
            }
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            for (int32 DJ = -1; DJ <= 1; ++DJ)
            {
                for (int32 DI = -1; DI <= 1; ++DI)
                {
                    if (DI == 0 && DJ == 0)
                    {
                        continue;
                    }
                    const int32 NI = I + DI;
                    const int32 NJ = J + DJ;
                    if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                    {
                        continue;
                    }
                    const int32 Next = NJ * Width + NI;
                    const int32 Id = HoleId[Next];
                    if (Id >= 0)
                    {
                        HoleMinDist[Id] = FMath::Min(HoleMinDist[Id], Dist[Index]);
                    }
                }
            }
        }

        bool bOpened = false;
        for (int32 Index = 0; Index < Count; ++Index)
        {
            if (!Connected[Index] || Lagoon[Index] || Dist[Index] < 0)
            {
                continue;
            }
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            int32 BestHole = -1;
            for (int32 DJ = -1; DJ <= 1 && BestHole < 0; ++DJ)
            {
                for (int32 DI = -1; DI <= 1; ++DI)
                {
                    if (DI == 0 && DJ == 0)
                    {
                        continue;
                    }
                    const int32 NI = I + DI;
                    const int32 NJ = J + DJ;
                    if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                    {
                        continue;
                    }
                    const int32 Id = HoleId[NJ * Width + NI];
                    if (Id >= 0)
                    {
                        BestHole = Id;
                        break;
                    }
                }
            }
            if (BestHole >= 0 && Dist[Index] > HoleMinDist[BestHole] + HoleOpenSlack)
            {
                Connected[Index] = 0;
                Blocked[Index] = 1;
                bOpened = true;
            }
        }
        if (!bOpened)
        {
            return;
        }
        FloodConnected();
    }
}

void FWashConnect::CloseNearPockets()
{
    const int32 Count = Width * Height;
    TArray<uint8> Morph;
    TArray<uint8> Closed;
    Morph.SetNumUninitialized(Count);
    Closed.SetNumUninitialized(Count);
    FMemory::Memcpy(Morph.GetData(), Connected.GetData(), Count);

    auto DilateOnce = [&](TArray<uint8>& Mask)
    {
        TArray<uint8> Next = Mask;
        for (int32 J = 0; J < Height; ++J)
        {
            for (int32 I = 0; I < Width; ++I)
            {
                if (!Mask[J * Width + I])
                {
                    continue;
                }
                for (int32 DJ = -1; DJ <= 1; ++DJ)
                {
                    for (int32 DI = -1; DI <= 1; ++DI)
                    {
                        const int32 NI = I + DI;
                        const int32 NJ = J + DJ;
                        if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                        {
                            continue;
                        }
                        Next[NJ * Width + NI] = 1;
                    }
                }
            }
        }
        Mask = MoveTemp(Next);
    };
    auto ErodeOnce = [&](TArray<uint8>& Mask)
    {
        TArray<uint8> Next = Mask;
        for (int32 J = 0; J < Height; ++J)
        {
            for (int32 I = 0; I < Width; ++I)
            {
                if (!Mask[J * Width + I])
                {
                    continue;
                }
                bool bKeep = true;
                for (int32 DJ = -1; DJ <= 1 && bKeep; ++DJ)
                {
                    for (int32 DI = -1; DI <= 1; ++DI)
                    {
                        const int32 NI = I + DI;
                        const int32 NJ = J + DJ;
                        if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height || !Mask[NJ * Width + NI])
                        {
                            bKeep = false;
                            break;
                        }
                    }
                }
                Next[J * Width + I] = bKeep ? 1 : 0;
            }
        }
        Mask = MoveTemp(Next);
    };

    for (int32 Pass = 0; Pass < PocketCloseCells; ++Pass)
    {
        DilateOnce(Morph);
    }
    for (int32 Pass = 0; Pass < PocketCloseCells; ++Pass)
    {
        ErodeOnce(Morph);
    }
    Closed = Morph;

    // A nearly closed C becomes a hole after the close. Drain the wrap
    // around that pocket so the remnant stays open to the lagoon.
    TArray<int32> Queue;
    Queue.Reserve(Count / 8);
    FMemory::Memzero(OpenDry.GetData(), Count);
    auto TryOpen = [&](int32 Index)
    {
        if (!Closed[Index] && !OpenDry[Index])
        {
            OpenDry[Index] = 1;
            Queue.Add(Index);
        }
    };
    for (int32 I = 0; I < Width; ++I)
    {
        TryOpen(I);
        TryOpen((Height - 1) * Width + I);
    }
    for (int32 J = 0; J < Height; ++J)
    {
        TryOpen(J * Width);
        TryOpen(J * Width + Width - 1);
    }
    for (int32 Head = 0; Head < Queue.Num(); ++Head)
    {
        const int32 Index = Queue[Head];
        const int32 I = Index % Width;
        const int32 J = Index / Width;
        const int32 Neighbours[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        for (const int32* Step : Neighbours)
        {
            const int32 NI = I + Step[0];
            const int32 NJ = J + Step[1];
            if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
            {
                continue;
            }
            TryOpen(NJ * Width + NI);
        }
    }

    TArray<uint8> Pocket;
    Pocket.SetNumZeroed(Count);
    int32 PocketCells = 0;
    for (int32 Seed = 0; Seed < Count; ++Seed)
    {
        if (Closed[Seed] || OpenDry[Seed] || Pocket[Seed])
        {
            continue;
        }
        Queue.Reset();
        Queue.Add(Seed);
        Pocket[Seed] = 1;
        int32 Area = 1;
        for (int32 Head = 0; Head < Queue.Num(); ++Head)
        {
            const int32 Index = Queue[Head];
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            const int32 Neighbours[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
            for (const int32* Step : Neighbours)
            {
                const int32 NI = I + Step[0];
                const int32 NJ = J + Step[1];
                if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                {
                    continue;
                }
                const int32 Next = NJ * Width + NI;
                if (!Closed[Next] && !OpenDry[Next] && !Pocket[Next])
                {
                    Pocket[Next] = 1;
                    Queue.Add(Next);
                    ++Area;
                }
            }
        }
        if (Area < PocketMinArea)
        {
            for (int32 Index : Queue)
            {
                Pocket[Index] = 0;
            }
        }
        else
        {
            PocketCells += Area;
        }
    }
    if (PocketCells == 0)
    {
        return;
    }

    for (int32 Pass = 0; Pass < PocketBreakCells; ++Pass)
    {
        DilateOnce(Pocket);
    }
    bool bBroke = false;
    for (int32 Index = 0; Index < Count; ++Index)
    {
        if (Pocket[Index] && Connected[Index] && !Lagoon[Index])
        {
            Connected[Index] = 0;
            Blocked[Index] = 1;
            bBroke = true;
        }
    }
    if (bBroke)
    {
        FloodConnected();
    }
}

void FWashConnect::DilateHoles(int32 Radius)
{
    if (Radius <= 0)
    {
        return;
    }
    const int32 Count = Width * Height;
    TArray<int32> Queue;
    Queue.Reserve(Count / 8);
    FMemory::Memzero(OpenDry.GetData(), Count);
    auto TryOpen = [&](int32 Index)
    {
        if (!Connected[Index] && !OpenDry[Index])
        {
            OpenDry[Index] = 1;
            Queue.Add(Index);
        }
    };
    for (int32 I = 0; I < Width; ++I)
    {
        TryOpen(I);
        TryOpen((Height - 1) * Width + I);
    }
    for (int32 J = 0; J < Height; ++J)
    {
        TryOpen(J * Width);
        TryOpen(J * Width + Width - 1);
    }
    for (int32 Head = 0; Head < Queue.Num(); ++Head)
    {
        const int32 Index = Queue[Head];
        const int32 I = Index % Width;
        const int32 J = Index / Width;
        const int32 Neighbours[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        for (const int32* Step : Neighbours)
        {
            const int32 NI = I + Step[0];
            const int32 NJ = J + Step[1];
            if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
            {
                continue;
            }
            TryOpen(NJ * Width + NI);
        }
    }

    TArray<uint8> Hole;
    Hole.SetNumZeroed(Count);
    for (int32 Index = 0; Index < Count; ++Index)
    {
        Hole[Index] = (!Connected[Index] && !OpenDry[Index]) ? 1 : 0;
    }
    for (int32 Pass = 0; Pass < Radius; ++Pass)
    {
        TArray<uint8> Next = Hole;
        for (int32 J = 0; J < Height; ++J)
        {
            for (int32 I = 0; I < Width; ++I)
            {
                if (!Hole[J * Width + I])
                {
                    continue;
                }
                for (int32 DJ = -1; DJ <= 1; ++DJ)
                {
                    for (int32 DI = -1; DI <= 1; ++DI)
                    {
                        const int32 NI = I + DI;
                        const int32 NJ = J + DJ;
                        if (NI < 0 || NJ < 0 || NI >= Width || NJ >= Height)
                        {
                            continue;
                        }
                        Next[NJ * Width + NI] = 1;
                    }
                }
            }
        }
        Hole = MoveTemp(Next);
    }
    for (int32 Index = 0; Index < Count; ++Index)
    {
        if (Hole[Index] && !Lagoon[Index])
        {
            Connected[Index] = 0;
            Blocked[Index] = 1;
        }
    }
}

void FWashConnect::UploadDisplay(const TArray<uint8>& Source)
{
    if (!Texture)
    {
        return;
    }
    FWashConnectUpload* Payload = new FWashConnectUpload();
    Payload->Region = FUpdateTextureRegion2D(0, 0, 0, 0, Width, Height);
    Payload->Bytes = Source;
    Texture->UpdateTextureRegions(0, 1, &Payload->Region, Width, 1, Payload->Bytes.GetData(),
        [Payload](uint8*, const FUpdateTextureRegion2D*)
        {
            delete Payload;
        });
}

void FWashConnect::Update(ALagoonSurface& Water, UMaterialInstanceDynamic& Dest, float DeltaSeconds, bool bEnabled)
{
    EnsureResources();
    Bind(Dest, bEnabled);
    if (!bEnabled || !Texture || Width <= 0 || Height <= 0)
    {
        return;
    }

    PendingSeconds += FMath::Max(DeltaSeconds, 0.f);
    FString WashRunMode;
    FParse::Value(FCommandLine::Get(), TEXT("WashRun="), WashRunMode);
    const bool bSyncDrain = !bHasDisplay
        || FParse::Param(FCommandLine::Get(), TEXT("WashDumpConnect"))
        || !WashRunMode.IsEmpty();

    if (bDrainInFlight)
    {
        if (!DrainFuture.IsReady())
        {
            return;
        }
        DrainFuture.Get();
        Connected = JobConnected;
        Lagoon = JobLagoon;
        bDrainInFlight = false;
        const float ReadyStep = FMath::Max(PendingSeconds, 1.e-3f);
        PendingSeconds = 0.f;
        PublishDisplay(Dest, ReadyStep, bEnabled);
        LastUpdateMs = float((FPlatformTime::Seconds() - JobStartSeconds) * 1000.0);
        return;
    }

    if (bHasDisplay && PendingSeconds < (1.f / ConnectHz))
    {
        return;
    }
    const float StepSeconds = FMath::Max(PendingSeconds, 1.e-3f);
    PendingSeconds = 0.f;

    float JoinStartCm = 0.f;
    float JoinEndCm = 4.4f;
    float SeawardBlendCm = 36.f;
    Dest.GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("JoinStartCm")), JoinStartCm);
    Dest.GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("JoinEndCm")), JoinEndCm);
    Dest.GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("SeawardBlendCm")), SeawardBlendCm);
    const float BodyStart = JoinStartCm + FMath::Max(SeawardBlendCm, 0.f);
    const float BodySoft = FMath::Max(JoinEndCm - JoinStartCm, 4.4f) + 8.f;
    const float BodyEnd = BodyStart + BodySoft;

    const double Start = FPlatformTime::Seconds();
    FLinearColor Packed[4];
    float Omega[4];
    float Harmonic = 0.f;
    float Ratio = 0.f;
    FVector Origin = FVector::ZeroVector;
    float Yaw = 0.f;
    Water.CopyPublishedWaves(Packed, Omega, Harmonic, Ratio, Origin, Yaw);

    ParallelFor(Height, [&](int32 J)
    {
        const float WorldY = MinYCm + (float(J) + 0.5f) * CellCm;
        for (int32 I = 0; I < Width; ++I)
        {
            const int32 Index = J * Width + I;
            const float WorldX = MinXCm + (float(I) + 0.5f) * CellCm;
            const float TerrainZ = TerrainCm(WorldX * 0.01f, WorldY * 0.01f);
            if (TerrainZ > SkipDryTerrainCm)
            {
                Cover[Index] = 0.f;
                Depth[Index] = -TerrainZ;
                Speed[Index] = 0.f;
                Film[Index] = 0.f;
                Sheet[Index] = 0.f;
                continue;
            }
            if (TerrainZ < SkipWetTerrainCm)
            {
                Cover[Index] = 1.f;
                Depth[Index] = -TerrainZ;
                Speed[Index] = 0.f;
                Film[Index] = 1.f;
                Sheet[Index] = 0.f;
                continue;
            }
            float WaterZ = 0.f;
            float VertSpeed = 0.f;
            SolveKeepLast(Packed, Omega, Harmonic, Ratio, Origin, Yaw, WorldX, WorldY, WaterZ, VertSpeed);
            const float DepthNow = WaterZ - TerrainZ;
            const float Advancing = FMath::Clamp(VertSpeed / 18.f, 0.f, 1.f);
            const float Runup = RunupCm * Advancing;
            const float Px = WorldX * 0.01f;
            const float Py = WorldY * 0.01f;
            const float Noise = 0.58f * FMath::Sin(Px * 2.15f + Py * 1.37f)
                + 0.42f * FMath::Sin(Px * 5.11f - Py * 3.62f + Packed[0].A);
            const float Level = DepthNow + ShoreFilmCm + Runup + EdgeNoiseCm * Noise;
            Cover[Index] = Smooth(-EdgeSoftCm, EdgeSoftCm, Level);
            Depth[Index] = DepthNow;
            Speed[Index] = VertSpeed;
            Film[Index] = FMath::Clamp((DepthNow + ShoreFilmCm + RunupCm) / (ShoreFilmCm + RunupCm), 0.f, 1.f);
            const float Body = Smooth(BodyStart, BodyEnd, DepthNow);
            Sheet[Index] = Cover[Index] * (1.f - Body);
        }
    });

    const int32 Count = Width * Height;
    FMemory::Memzero(Blocked.GetData(), Count);
    BuildLagoon();
    FloodConnected();
    // Open enclosed Sheet holes along lagoon distance. Morphological pocket
    // punches and hole dilate left rectangular inland bites, so they stay off.
    OpenEnclosedHoles();
    const double AfterFlood = FPlatformTime::Seconds();
    if (!bSyncDrain)
    {
        JobCover = Cover;
        JobDepth = Depth;
        JobFilm = Film;
        JobLagoon = Lagoon;
        JobConnected = Connected;
        JobStepSeconds = StepSeconds;
        JobStartSeconds = Start;
        bDrainInFlight = true;
        DrainFuture = Async(EAsyncExecution::ThreadPool, [this]()
        {
            ApplyConnectedWash(Width, Height, JobCover, JobDepth, JobFilm, JobLagoon, JobConnected);
        });
        LastUpdateMs = float((AfterFlood - Start) * 1000.0);
        return;
    }

    ApplyConnectedWash(Width, Height, Cover, Depth, Film, Lagoon, Connected);
    PublishDisplay(Dest, StepSeconds, bEnabled);
    LastUpdateMs = float((FPlatformTime::Seconds() - Start) * 1000.0);
}

void FWashConnect::PublishDisplay(UMaterialInstanceDynamic& Dest, float StepSeconds, bool bEnabled)
{
    const int32 Count = Width * Height;
    // Separable blur keeps the 10 cm mask from printing a grid, then drained
    // cells are forced back to zero so a hole cannot refill.
    for (int32 J = 0; J < Height; ++J)
    {
        for (int32 I = 0; I < Width; ++I)
        {
            int32 Sum = 0;
            int32 Samples = 0;
            for (int32 DI = -BlurRadius; DI <= BlurRadius; ++DI)
            {
                const int32 NI = I + DI;
                if (NI < 0 || NI >= Width)
                {
                    continue;
                }
                Sum += Connected[J * Width + NI] ? 255 : 0;
                ++Samples;
            }
            Blur[J * Width + I] = uint8(Samples > 0 ? Sum / Samples : 0);
        }
    }
    for (int32 J = 0; J < Height; ++J)
    {
        for (int32 I = 0; I < Width; ++I)
        {
            int32 Sum = 0;
            int32 Samples = 0;
            for (int32 DJ = -BlurRadius; DJ <= BlurRadius; ++DJ)
            {
                const int32 NJ = J + DJ;
                if (NJ < 0 || NJ >= Height)
                {
                    continue;
                }
                Sum += Blur[NJ * Width + I];
                ++Samples;
            }
            Blur[J * Width + I] = uint8(Samples > 0 ? Sum / Samples : 0);
        }
    }

    const float Blend = 1.f - FMath::Exp(-StepSeconds / TemporalTau);
    for (int32 Index = 0; Index < Count; ++Index)
    {
        float Soft = float(Blur[Index]);
        if (!Connected[Index])
        {
            Soft = 0.f;
        }
        else if (Lagoon[Index])
        {
            Soft = 255.f;
        }
        const float Prev = bHasDisplay ? float(Display[Index]) : Soft;
        Display[Index] = uint8(FMath::Clamp(FMath::RoundToInt(FMath::Lerp(Prev, Soft, Blend)), 0, 255));
    }

    UploadDisplay(Display);
    bHasDisplay = true;
    Bind(Dest, bEnabled);
}
