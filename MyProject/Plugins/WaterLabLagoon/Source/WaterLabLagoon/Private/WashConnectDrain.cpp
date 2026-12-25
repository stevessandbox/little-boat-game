#include "WashConnectDrain.h"

namespace
{
    struct FGrid
    {
        int32 Width = 0;
        int32 Height = 0;
        int32 Count = 0;

        int32 Index(int32 I, int32 J) const { return J * Width + I; }
        bool In(int32 I, int32 J) const { return I >= 0 && J >= 0 && I < Width && J < Height; }
    };

    struct FDrainTls
    {
        TArray<int32> Queue;
        TArray<int32> Chamfer;
        TArray<int32> Dist;
        TArray<int32> RowPref;
        TArray<int32> ColPref;
        TArray<uint8> Seen;
        TArray<uint8> Buf0;
        TArray<uint8> Buf1;
        TArray<uint8> Buf2;
        TArray<uint8> Buf3;
        int32 Count = 0;
        int32 Width = 0;
        int32 Height = 0;

        void Ensure(int32 InCount, int32 InWidth = 0, int32 InHeight = 0)
        {
            if (Count == InCount && (InWidth == 0 || Width == InWidth))
            {
                return;
            }
            Count = InCount;
            Width = InWidth;
            Height = InHeight;
            Queue.SetNumUninitialized(InCount);
            Chamfer.SetNumUninitialized(InCount);
            Dist.SetNumUninitialized(InCount);
            Seen.SetNumUninitialized(InCount);
            Buf0.SetNumUninitialized(InCount);
            Buf1.SetNumUninitialized(InCount);
            Buf2.SetNumUninitialized(InCount);
            Buf3.SetNumUninitialized(InCount);
            if (InWidth > 0 && InHeight > 0)
            {
                RowPref.SetNumUninitialized(InHeight * (InWidth + 1));
                ColPref.SetNumUninitialized(InWidth * (InHeight + 1));
            }
        }
    };

    FDrainTls& DrainTls()
    {
        static FDrainTls Tls;
        return Tls;
    }

    void Dilate4(const FGrid& Grid, const TArray<uint8>& In, TArray<uint8>& Out, int32 Radius)
    {
        if (Radius <= 0)
        {
            Out = In;
            return;
        }
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count);
        int32* Dist = Tls.Chamfer.GetData();
        const uint8* InPtr = In.GetData();
        const int32 Inf = Radius + 1;
        const int32 Width = Grid.Width;
        const int32 Height = Grid.Height;
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Dist[Index] = InPtr[Index] ? 0 : Inf;
        }
        for (int32 J = 0; J < Height; ++J)
        {
            const int32 Row = J * Width;
            for (int32 I = 0; I < Width; ++I)
            {
                const int32 Index = Row + I;
                int32 Best = Dist[Index];
                if (I > 0)
                {
                    Best = FMath::Min(Best, Dist[Index - 1] + 1);
                }
                if (J > 0)
                {
                    Best = FMath::Min(Best, Dist[Index - Width] + 1);
                }
                Dist[Index] = Best;
            }
        }
        for (int32 J = Height - 1; J >= 0; --J)
        {
            const int32 Row = J * Width;
            for (int32 I = Width - 1; I >= 0; --I)
            {
                const int32 Index = Row + I;
                int32 Best = Dist[Index];
                if (I + 1 < Width)
                {
                    Best = FMath::Min(Best, Dist[Index + 1] + 1);
                }
                if (J + 1 < Height)
                {
                    Best = FMath::Min(Best, Dist[Index + Width] + 1);
                }
                Dist[Index] = Best;
            }
        }
        if (Out.Num() != Grid.Count)
        {
            Out.SetNumUninitialized(Grid.Count);
        }
        uint8* OutPtr = Out.GetData();
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            OutPtr[Index] = Dist[Index] <= Radius ? 1 : 0;
        }
    }

    void Adjacent4(const FGrid& Grid, const TArray<uint8>& In, TArray<uint8>& Out)
    {
        Dilate4(Grid, In, Out, 1);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (In[Index])
            {
                Out[Index] = 0;
            }
        }
    }

    void TryWalk8(const int32* DistOrNeg, uint8* Mark, const uint8* Walk, int32* Queue, int32& Tail, int32 Neighbor, int32 NextDist, bool bDist)
    {
        if (!Walk[Neighbor])
        {
            return;
        }
        if (bDist)
        {
            int32* Dist = const_cast<int32*>(DistOrNeg);
            if (Dist[Neighbor] >= 0)
            {
                return;
            }
            Dist[Neighbor] = NextDist;
        }
        else
        {
            if (Mark[Neighbor])
            {
                return;
            }
            Mark[Neighbor] = 1;
        }
        Queue[Tail++] = Neighbor;
    }

    void Flood8(const FGrid& Grid, const TArray<uint8>& Seed, const TArray<uint8>& Walk, TArray<uint8>& Out)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count);
        Out.SetNumUninitialized(Grid.Count);
        uint8* OutPtr = Out.GetData();
        const uint8* SeedPtr = Seed.GetData();
        const uint8* WalkPtr = Walk.GetData();
        FMemory::Memzero(OutPtr, Grid.Count);
        int32* Queue = Tls.Queue.GetData();
        int32 Tail = 0;
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (SeedPtr[Index] && WalkPtr[Index])
            {
                OutPtr[Index] = 1;
                Queue[Tail++] = Index;
            }
        }
        const int32 Width = Grid.Width;
        const int32 Height = Grid.Height;
        for (int32 Head = 0; Head < Tail; ++Head)
        {
            const int32 Index = Queue[Head];
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            if (I > 0)
            {
                TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index - 1, 0, false);
                if (J > 0) TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index - Width - 1, 0, false);
                if (J + 1 < Height) TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index + Width - 1, 0, false);
            }
            if (I + 1 < Width)
            {
                TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index + 1, 0, false);
                if (J > 0) TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index - Width + 1, 0, false);
                if (J + 1 < Height) TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index + Width + 1, 0, false);
            }
            if (J > 0) TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index - Width, 0, false);
            if (J + 1 < Height) TryWalk8(nullptr, OutPtr, WalkPtr, Queue, Tail, Index + Width, 0, false);
        }
    }

    void Dist8(const FGrid& Grid, const TArray<uint8>& Seed, const TArray<uint8>& Walk, TArray<int32>& Dist)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count);
        Dist.SetNumUninitialized(Grid.Count);
        int32* DistPtr = Dist.GetData();
        const uint8* SeedPtr = Seed.GetData();
        const uint8* WalkPtr = Walk.GetData();
        int32* Queue = Tls.Queue.GetData();
        int32 Tail = 0;
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (SeedPtr[Index] && WalkPtr[Index])
            {
                DistPtr[Index] = 0;
                Queue[Tail++] = Index;
            }
            else
            {
                DistPtr[Index] = -1;
            }
        }
        const int32 Width = Grid.Width;
        const int32 Height = Grid.Height;
        for (int32 Head = 0; Head < Tail; ++Head)
        {
            const int32 Index = Queue[Head];
            const int32 NextDist = DistPtr[Index] + 1;
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            if (I > 0)
            {
                TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index - 1, NextDist, true);
                if (J > 0) TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index - Width - 1, NextDist, true);
                if (J + 1 < Height) TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index + Width - 1, NextDist, true);
            }
            if (I + 1 < Width)
            {
                TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index + 1, NextDist, true);
                if (J > 0) TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index - Width + 1, NextDist, true);
                if (J + 1 < Height) TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index + Width + 1, NextDist, true);
            }
            if (J > 0) TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index - Width, NextDist, true);
            if (J + 1 < Height) TryWalk8(DistPtr, nullptr, WalkPtr, Queue, Tail, Index + Width, NextDist, true);
        }
    }

    void OrWalk(const FGrid& Grid, const TArray<uint8>& A, const TArray<uint8>& B, TArray<uint8>& Out)
    {
        if (Out.Num() != Grid.Count)
        {
            Out.SetNumUninitialized(Grid.Count);
        }
        uint8* OutPtr = Out.GetData();
        const uint8* APtr = A.GetData();
        const uint8* BPtr = B.GetData();
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            OutPtr[Index] = (APtr[Index] || BPtr[Index]) ? 1 : 0;
        }
    }

    void OpenDryInland(const FGrid& Grid, const TArray<uint8>& Wet, TArray<uint8>& OpenDry)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count);
        OpenDry.SetNumUninitialized(Grid.Count);
        uint8* OpenPtr = OpenDry.GetData();
        const uint8* WetPtr = Wet.GetData();
        FMemory::Memzero(OpenPtr, Grid.Count);
        int32* Queue = Tls.Queue.GetData();
        int32 Tail = 0;
        const int32 Width = Grid.Width;
        const int32 Height = Grid.Height;
        for (int32 J = 0; J < Height; ++J)
        {
            const int32 Index = J * Width + (Width - 1);
            if (!WetPtr[Index])
            {
                OpenPtr[Index] = 1;
                Queue[Tail++] = Index;
            }
        }
        for (int32 Head = 0; Head < Tail; ++Head)
        {
            const int32 Index = Queue[Head];
            const int32 I = Index % Width;
            const int32 J = Index / Width;
            const int32 Neighbor[4] = {
                I + 1 < Width ? Index + 1 : -1,
                I > 0 ? Index - 1 : -1,
                J + 1 < Height ? Index + Width : -1,
                J > 0 ? Index - Width : -1
            };
            for (int32 Next : Neighbor)
            {
                if (Next >= 0 && !WetPtr[Next] && !OpenPtr[Next])
                {
                    OpenPtr[Next] = 1;
                    Queue[Tail++] = Next;
                }
            }
        }
    }

    void EnclosedHoles(const FGrid& Grid, const TArray<uint8>& Connected, const TArray<uint8>& Lagoon, TArray<uint8>& Holes, TArray<uint8>& OpenDry)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count);
        TArray<uint8>& Wet = Tls.Buf2;
        OrWalk(Grid, Connected, Lagoon, Wet);
        OpenDryInland(Grid, Wet, OpenDry);
        if (Holes.Num() != Grid.Count)
        {
            Holes.SetNumUninitialized(Grid.Count);
        }
        uint8* HolePtr = Holes.GetData();
        const uint8* WetPtr = Wet.GetData();
        const uint8* OpenPtr = OpenDry.GetData();
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            HolePtr[Index] = (!WetPtr[Index] && !OpenPtr[Index]) ? 1 : 0;
        }
    }

    void BuildWetPrefix(const FGrid& Grid, const TArray<uint8>& Wet, TArray<int32>& RowPref, TArray<int32>& ColPref)
    {
        const int32 RowStride = Grid.Width + 1;
        const int32 ColStride = Grid.Height + 1;
        if (RowPref.Num() != Grid.Height * RowStride)
        {
            RowPref.SetNumUninitialized(Grid.Height * RowStride);
        }
        if (ColPref.Num() != Grid.Width * ColStride)
        {
            ColPref.SetNumUninitialized(Grid.Width * ColStride);
        }
        int32* RowPtr = RowPref.GetData();
        int32* ColPtr = ColPref.GetData();
        const uint8* WetPtr = Wet.GetData();
        for (int32 J = 0; J < Grid.Height; ++J)
        {
            RowPtr[J * RowStride] = 0;
            const int32 Row = J * Grid.Width;
            for (int32 I = 0; I < Grid.Width; ++I)
            {
                RowPtr[J * RowStride + I + 1] = RowPtr[J * RowStride + I] + (WetPtr[Row + I] ? 1 : 0);
            }
        }
        for (int32 I = 0; I < Grid.Width; ++I)
        {
            ColPtr[I * ColStride] = 0;
            for (int32 J = 0; J < Grid.Height; ++J)
            {
                ColPtr[I * ColStride + J + 1] = ColPtr[I * ColStride + J] + (WetPtr[J * Grid.Width + I] ? 1 : 0);
            }
        }
    }

    bool AnyWetRangePref(const FGrid& Grid, const TArray<int32>& RowPref, int32 J, int32 I0, int32 I1)
    {
        I0 = FMath::Clamp(I0, 0, Grid.Width);
        I1 = FMath::Clamp(I1, 0, Grid.Width);
        if (I0 >= I1)
        {
            return false;
        }
        return RowPref[J * (Grid.Width + 1) + I1] > RowPref[J * (Grid.Width + 1) + I0];
    }

    bool AnyWetColPref(const FGrid& Grid, const TArray<int32>& ColPref, int32 I, int32 J0, int32 J1)
    {
        J0 = FMath::Clamp(J0, 0, Grid.Height);
        J1 = FMath::Clamp(J1, 0, Grid.Height);
        if (J0 >= J1)
        {
            return false;
        }
        return ColPref[I * (Grid.Height + 1) + J1] > ColPref[I * (Grid.Height + 1) + J0];
    }

    int32 SideCountPref(
        const FGrid& Grid,
        const TArray<int32>& RowPref,
        const TArray<int32>& ColPref,
        int32 I,
        int32 J,
        int32 Reach)
    {
        int32 Sides = 0;
        if (AnyWetRangePref(Grid, RowPref, J, I - Reach, I)) ++Sides;
        if (AnyWetRangePref(Grid, RowPref, J, I + 1, I + 1 + Reach)) ++Sides;
        if (AnyWetColPref(Grid, ColPref, I, J - Reach, J)) ++Sides;
        if (AnyWetColPref(Grid, ColPref, I, J + 1, J + 1 + Reach)) ++Sides;
        return Sides;
    }

    void KeepLargeComponents(const FGrid& Grid, const TArray<uint8>& Seed, int32 MinArea, TArray<uint8>& Keep)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count);
        Keep.SetNumUninitialized(Grid.Count);
        uint8* KeepPtr = Keep.GetData();
        uint8* Seen = Tls.Seen.GetData();
        const uint8* SeedPtr = Seed.GetData();
        FMemory::Memzero(KeepPtr, Grid.Count);
        FMemory::Memzero(Seen, Grid.Count);
        int32* Queue = Tls.Queue.GetData();
        const int32 Width = Grid.Width;
        const int32 Height = Grid.Height;
        for (int32 SeedIndex = 0; SeedIndex < Grid.Count; ++SeedIndex)
        {
            if (!SeedPtr[SeedIndex] || Seen[SeedIndex])
            {
                continue;
            }
            int32 Tail = 0;
            Queue[Tail++] = SeedIndex;
            Seen[SeedIndex] = 1;
            for (int32 Head = 0; Head < Tail; ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Width;
                const int32 J = Index / Width;
                const int32 Neighbor[4] = {
                    I + 1 < Width ? Index + 1 : -1,
                    I > 0 ? Index - 1 : -1,
                    J + 1 < Height ? Index + Width : -1,
                    J > 0 ? Index - Width : -1
                };
                for (int32 Next : Neighbor)
                {
                    if (Next >= 0 && SeedPtr[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue[Tail++] = Next;
                    }
                }
            }
            if (Tail >= MinArea)
            {
                for (int32 Head = 0; Head < Tail; ++Head)
                {
                    KeepPtr[Queue[Head]] = 1;
                }
            }
        }
    }

    void SidedPockets(
        const FGrid& Grid,
        const TArray<uint8>& Connected,
        const TArray<uint8>& Lagoon,
        int32 Reach,
        int32 MinArea,
        int32 MinSides,
        TArray<uint8>& Pocket,
        TArray<uint8>& Holes)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count, Grid.Width, Grid.Height);
        TArray<uint8>& Wet = Tls.Buf0;
        OrWalk(Grid, Connected, Lagoon, Wet);
        TArray<uint8>& OpenDry = Tls.Buf1;
        EnclosedHoles(Grid, Connected, Lagoon, Holes, OpenDry);
        // EnclosedHoles uses Buf2 for its wet mask, so rebuild the sided wet mask.
        OrWalk(Grid, Connected, Lagoon, Wet);
        TArray<uint8>& Near = Tls.Buf2;
        Dilate4(Grid, Wet, Near, Reach);
        BuildWetPrefix(Grid, Wet, Tls.RowPref, Tls.ColPref);
        TArray<uint8>& Seed = Tls.Buf3;
        uint8* SeedPtr = Seed.GetData();
        FMemory::Memzero(SeedPtr, Grid.Count);
        const uint8* OpenPtr = OpenDry.GetData();
        const uint8* NearPtr = Near.GetData();
        for (int32 J = 0; J < Grid.Height; ++J)
        {
            for (int32 I = 0; I < Grid.Width; ++I)
            {
                const int32 Index = Grid.Index(I, J);
                if (OpenPtr[Index] && NearPtr[Index] && SideCountPref(Grid, Tls.RowPref, Tls.ColPref, I, J, Reach) >= MinSides)
                {
                    SeedPtr[Index] = 1;
                }
            }
        }
        KeepLargeComponents(Grid, Seed, MinArea, Pocket);
    }

    void LocalBays(const FGrid& Grid, const TArray<uint8>& Connected, const TArray<uint8>& Lagoon, int32 Reach, int32 MinArea, TArray<uint8>& Bays)
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count, Grid.Width, Grid.Height);
        TArray<uint8>& Wet = Tls.Buf0;
        OrWalk(Grid, Connected, Lagoon, Wet);
        TArray<uint8>& OpenDry = Tls.Buf1;
        OpenDryInland(Grid, Wet, OpenDry);
        TArray<uint8>& Near = Tls.Buf2;
        Dilate4(Grid, Wet, Near, Reach);
        BuildWetPrefix(Grid, Wet, Tls.RowPref, Tls.ColPref);
        TArray<uint8>& Seed = Tls.Buf3;
        uint8* SeedPtr = Seed.GetData();
        FMemory::Memzero(SeedPtr, Grid.Count);
        const uint8* OpenPtr = OpenDry.GetData();
        const uint8* NearPtr = Near.GetData();
        for (int32 J = 0; J < Grid.Height; ++J)
        {
            for (int32 I = 0; I < Grid.Width; ++I)
            {
                const int32 Index = Grid.Index(I, J);
                if (OpenPtr[Index] && NearPtr[Index] && SideCountPref(Grid, Tls.RowPref, Tls.ColPref, I, J, Reach) >= 3)
                {
                    SeedPtr[Index] = 1;
                }
            }
        }
        KeepLargeComponents(Grid, Seed, MinArea, Bays);
    }

    void PalePockets(
        const FGrid& Grid,
        const TArray<uint8>& Conn,
        const TArray<uint8>& Lagoon,
        const TArray<float>& Cover,
        const TArray<float>& Film,
        float PaleFilm,
        float HighFilm,
        int32 Reach,
        int32 MinArea,
        TArray<uint8>& Keep)
    {
        TArray<uint8> Wet;
        OrWalk(Grid, Conn, Lagoon, Wet);
        TArray<uint8> High;
        High.SetNumUninitialized(Grid.Count);
        TArray<uint8> Seed;
        Seed.SetNumZeroed(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            High[Index] = (Wet[Index] && Film[Index] >= HighFilm) ? 1 : 0;
        }
        TArray<int32> RowPref;
        TArray<int32> ColPref;
        BuildWetPrefix(Grid, High, RowPref, ColPref);
        for (int32 J = 0; J < Grid.Height; ++J)
        {
            for (int32 I = 0; I < Grid.Width; ++I)
            {
                const int32 Index = Grid.Index(I, J);
                if (Wet[Index] && !Lagoon[Index] && Cover[Index] >= 0.70f && Film[Index] <= PaleFilm
                    && SideCountPref(Grid, RowPref, ColPref, I, J, Reach) >= 3)
                {
                    Seed[Index] = 1;
                }
            }
        }
        KeepLargeComponents(Grid, Seed, MinArea, Keep);
    }

    void Peel(const FGrid& Grid, const TArray<uint8>& Conn, const TArray<uint8>& Lagoon, const TArray<uint8>& Bays, int32 Slack, int32 Passes, TArray<uint8>& Out)
    {
        Out = Conn;
        TArray<uint8> Walk;
        TArray<int32> Dist;
        TArray<uint8> NearBay;
        bool bHasBay = false;
        const uint8* BayPtr = Bays.GetData();
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (BayPtr[Index])
            {
                bHasBay = true;
                break;
            }
        }
        if (bHasBay)
        {
            // One lagoon-distance field plus a bounded wash flood replaces the
            // old 24-pass dilate/drop loop. The flood walks inland from wash
            // beside the bay while lagoon distance stays past the mouth.
            OrWalk(Grid, Out, Lagoon, Walk);
            Dist8(Grid, Lagoon, Walk, Dist);
            Dilate4(Grid, Bays, NearBay, 1);
            const uint8* OutPtr = Out.GetData();
            const uint8* LagoonPtr = Lagoon.GetData();
            const uint8* NearPtr = NearBay.GetData();
            const int32* DistPtr = Dist.GetData();
            int32 MouthMin = MAX_int32;
            for (int32 Index = 0; Index < Grid.Count; ++Index)
            {
                if (OutPtr[Index] && !LagoonPtr[Index] && NearPtr[Index])
                {
                    MouthMin = FMath::Min(MouthMin, DistPtr[Index]);
                }
            }
            if (MouthMin != MAX_int32)
            {
                FDrainTls& Tls = DrainTls();
                Tls.Ensure(Grid.Count);
                int32* Queue = Tls.Queue.GetData();
                int32* Depth = Tls.Dist.GetData();
                uint8* Seen = Tls.Seen.GetData();
                uint8* OutWrite = Out.GetData();
                FMemory::Memzero(Seen, Grid.Count);
                int32 Tail = 0;
                const int32 Limit = MouthMin + Slack;
                for (int32 Index = 0; Index < Grid.Count; ++Index)
                {
                    if (OutWrite[Index] && !LagoonPtr[Index] && NearPtr[Index] && DistPtr[Index] > Limit)
                    {
                        OutWrite[Index] = 0;
                        Seen[Index] = 1;
                        Depth[Index] = 1;
                        Queue[Tail++] = Index;
                    }
                }
                const int32 Width = Grid.Width;
                const int32 Height = Grid.Height;
                for (int32 Head = 0; Head < Tail; ++Head)
                {
                    const int32 Index = Queue[Head];
                    if (Depth[Index] >= Passes)
                    {
                        continue;
                    }
                    const int32 I = Index % Width;
                    const int32 J = Index / Width;
                    const int32 Neighbor[4] = {
                        I + 1 < Width ? Index + 1 : -1,
                        I > 0 ? Index - 1 : -1,
                        J + 1 < Height ? Index + Width : -1,
                        J > 0 ? Index - Width : -1
                    };
                    for (int32 Next : Neighbor)
                    {
                        if (Next >= 0 && !Seen[Next] && OutWrite[Next] && !LagoonPtr[Next] && DistPtr[Next] > Limit)
                        {
                            Seen[Next] = 1;
                            Depth[Next] = Depth[Index] + 1;
                            OutWrite[Next] = 0;
                            Queue[Tail++] = Next;
                        }
                    }
                }
            }
        }
        OrWalk(Grid, Out, Lagoon, Walk);
        Flood8(Grid, Lagoon, Walk, Out);
    }

    void FloodKept(const FGrid& Grid, const TArray<uint8>& Seed, TArray<uint8>& Kept, const TArray<uint8>& Lagoon)
    {
        TArray<uint8> Walk;
        OrWalk(Grid, Kept, Lagoon, Walk);
        TArray<uint8> Flooded;
        Flood8(Grid, Seed, Walk, Flooded);
        Kept = MoveTemp(Flooded);
    }

    void MakeDisplay(const FGrid& Grid, const TArray<uint8>& Kept, const TArray<uint8>& ShownLag, const TArray<uint8>& Lagoon, TArray<uint8>& Display)
    {
        Display.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Display[Index] = ((Kept[Index] && !Lagoon[Index]) || ShownLag[Index]) ? 1 : 0;
        }
    }

    void FinishDisplay(const FGrid& Grid, TArray<uint8>& Kept, const TArray<uint8>& ShownLag, const TArray<uint8>& Lagoon, TArray<uint8>& Display)
    {
        FloodKept(Grid, ShownLag, Kept, Lagoon);
        MakeDisplay(Grid, Kept, ShownLag, Lagoon, Display);
    }

    float Median(TArray<float>& Values)
    {
        if (Values.Num() == 0)
        {
            return -1.f;
        }
        Values.Sort();
        const int32 Mid = Values.Num() / 2;
        if ((Values.Num() & 1) != 0)
        {
            return Values[Mid];
        }
        return 0.5f * (Values[Mid - 1] + Values[Mid]);
    }

    void DrainWashNear(const FGrid& Grid, TArray<uint8>& Kept, const TArray<uint8>& Lagoon, const TArray<uint8>& Region, int32 Radius)
    {
        TArray<uint8> Near;
        Dilate4(Grid, Region, Near, Radius);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Kept[Index] && !Lagoon[Index] && Near[Index])
            {
                Kept[Index] = 0;
            }
        }
    }

    void RefreshShown(const FGrid& Grid, const TArray<uint8>& Lagoon, const TArray<uint8>& Display, TArray<uint8>& Shown)
    {
        Shown.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
    }

    void DropSmallDisplay(const FGrid& Grid, TArray<uint8>& Kept, TArray<uint8>& Shown, const TArray<uint8>& Lagoon, TArray<uint8>& Display, int32 MaxArea)
    {
        RefreshShown(Grid, Lagoon, Display, Shown);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        int32 Best = 0;
        TArray<int32> BestCells;
        TArray<TArray<int32>> Parts;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Display[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Display[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (Queue.Num() > Best)
            {
                if (BestCells.Num() > 0)
                {
                    Parts.Add(BestCells);
                }
                Best = Queue.Num();
                BestCells = Queue;
            }
            else
            {
                Parts.Add(Queue);
            }
        }
        for (const TArray<int32>& Part : Parts)
        {
            if (Part.Num() <= MaxArea)
            {
                for (int32 Index : Part)
                {
                    Kept[Index] = 0;
                    Shown[Index] = 0;
                }
            }
        }
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    void ProtectShoreWash(const FGrid& Grid, const TArray<uint8>& Display, const TArray<uint8>& Lagoon, const TArray<uint8>& Shown, int32 Keep, TArray<uint8>& Protect)
    {
        Protect.SetNumZeroed(Grid.Count);
        for (int32 J = 0; J < Grid.Height; ++J)
        {
            int32 I = 0;
            while (I < Grid.Width)
            {
                if (!Shown[Grid.Index(I, J)])
                {
                    ++I;
                    continue;
                }
                while (I < Grid.Width && Shown[Grid.Index(I, J)])
                {
                    ++I;
                }
                int32 Marked = 0;
                while (I < Grid.Width && Display[Grid.Index(I, J)] && !Lagoon[Grid.Index(I, J)] && Marked < Keep)
                {
                    Protect[Grid.Index(I, J)] = 1;
                    ++Marked;
                    ++I;
                }
            }
        }
    }

    void PeelWraps(const FGrid& Grid, TArray<uint8>& Kept, TArray<uint8>& Shown, const TArray<uint8>& Lagoon, TArray<uint8>& Display)
    {
        constexpr int32 Reach = 12;
        constexpr int32 MinArea = 3;
        constexpr int32 MaxArea = 220;
        constexpr int32 Slack = 0;
        constexpr int32 Passes = 8;
        constexpr int32 Keep = 3;
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count, Grid.Width, Grid.Height);
        TArray<uint8> HoleMask;
        TArray<uint8>& OpenDry = Tls.Buf0;
        TArray<uint8>& Wrap = Tls.Buf1;
        TArray<uint8>& Bay = Tls.Buf3;
        TArray<uint8> Protect;
        TArray<uint8> Drop;
        TArray<uint8> Marked;
        TArray<uint8> Walk;
        TArray<int32> Dist;
        TArray<int32> Adj;
        TArray<TArray<int32>> BayParts;
        for (int32 Pass = 0; Pass < Passes; ++Pass)
        {
            RefreshShown(Grid, Lagoon, Display, Shown);
            EnclosedHoles(Grid, Display, Shown, HoleMask, OpenDry);
            BuildWetPrefix(Grid, Display, Tls.RowPref, Tls.ColPref);
            uint8* WrapPtr = Wrap.GetData();
            FMemory::Memzero(WrapPtr, Grid.Count);
            const uint8* OpenPtr = OpenDry.GetData();
            for (int32 J = 0; J < Grid.Height; ++J)
            {
                for (int32 I = 0; I < Grid.Width; ++I)
                {
                    const int32 Index = Grid.Index(I, J);
                    if (!OpenPtr[Index])
                    {
                        continue;
                    }
                    const bool bSeaward = AnyWetRangePref(Grid, Tls.RowPref, J, I - Reach, I);
                    const bool bInland = AnyWetRangePref(Grid, Tls.RowPref, J, I + 1, I + 1 + Reach);
                    if (bSeaward && bInland)
                    {
                        WrapPtr[Index] = 1;
                    }
                }
            }
            uint8* BayPtr = Bay.GetData();
            uint8* Seen = Tls.Seen.GetData();
            int32* Queue = Tls.Queue.GetData();
            FMemory::Memzero(BayPtr, Grid.Count);
            FMemory::Memzero(Seen, Grid.Count);
            BayParts.Reset();
            const int32 GridW = Grid.Width;
            const int32 GridH = Grid.Height;
            for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
            {
                if (!WrapPtr[Seed] || Seen[Seed])
                {
                    continue;
                }
                int32 Tail = 0;
                Queue[Tail++] = Seed;
                Seen[Seed] = 1;
                for (int32 Head = 0; Head < Tail; ++Head)
                {
                    const int32 Index = Queue[Head];
                    const int32 I = Index % GridW;
                    const int32 J = Index / GridW;
                    const int32 Neighbor[4] = {
                        I + 1 < GridW ? Index + 1 : -1,
                        I > 0 ? Index - 1 : -1,
                        J + 1 < GridH ? Index + GridW : -1,
                        J > 0 ? Index - GridW : -1
                    };
                    for (int32 Next : Neighbor)
                    {
                        if (Next >= 0 && WrapPtr[Next] && !Seen[Next])
                        {
                            Seen[Next] = 1;
                            Queue[Tail++] = Next;
                        }
                    }
                }
                if (Tail >= MinArea && Tail <= MaxArea)
                {
                    TArray<int32> Part;
                    Part.Append(Queue, Tail);
                    BayParts.Add(MoveTemp(Part));
                    for (int32 Head = 0; Head < Tail; ++Head)
                    {
                        BayPtr[Queue[Head]] = 1;
                    }
                }
            }
            if (BayParts.Num() == 0)
            {
                break;
            }
            OrWalk(Grid, Display, Lagoon, Walk);
            Dist8(Grid, Shown, Walk, Dist);
            ProtectShoreWash(Grid, Display, Lagoon, Shown, Keep, Protect);
            if (Drop.Num() != Grid.Count)
            {
                Drop.SetNumUninitialized(Grid.Count);
                Marked.SetNumUninitialized(Grid.Count);
            }
            uint8* DropPtr = Drop.GetData();
            uint8* MarkPtr = Marked.GetData();
            FMemory::Memzero(DropPtr, Grid.Count);
            FMemory::Memzero(MarkPtr, Grid.Count);
            const int32* DistPtr = Dist.GetData();
            const uint8* DisplayPtr = Display.GetData();
            const uint8* LagoonPtr = Lagoon.GetData();
            const uint8* ProtectPtr = Protect.GetData();
            for (const TArray<int32>& Part : BayParts)
            {
                Adj.Reset();
                for (int32 Index : Part)
                {
                    const int32 I = Index % GridW;
                    const int32 J = Index / GridW;
                    const int32 Neighbor[4] = {
                        I + 1 < GridW ? Index + 1 : -1,
                        I > 0 ? Index - 1 : -1,
                        J + 1 < GridH ? Index + GridW : -1,
                        J > 0 ? Index - GridW : -1
                    };
                    for (int32 Next : Neighbor)
                    {
                        if (Next >= 0 && DisplayPtr[Next] && !LagoonPtr[Next] && !ProtectPtr[Next] && !MarkPtr[Next])
                        {
                            MarkPtr[Next] = 1;
                            Adj.Add(Next);
                        }
                    }
                }
                int32 Mouth = TNumericLimits<int32>::Max();
                bool bHasAdj = false;
                for (int32 Index : Adj)
                {
                    bHasAdj = true;
                    if (DistPtr[Index] >= 0)
                    {
                        Mouth = FMath::Min(Mouth, DistPtr[Index]);
                    }
                }
                if (!bHasAdj)
                {
                    for (int32 Index : Adj)
                    {
                        MarkPtr[Index] = 0;
                    }
                    continue;
                }
                if (Mouth == TNumericLimits<int32>::Max())
                {
                    Mouth = 0;
                }
                for (int32 Index : Adj)
                {
                    if (DistPtr[Index] > Mouth + Slack)
                    {
                        DropPtr[Index] = 1;
                    }
                    MarkPtr[Index] = 0;
                }
            }
            for (int32 J = 0; J < Grid.Height; ++J)
            {
                int32 InlandWrap = -1;
                for (int32 I = 0; I < Grid.Width; ++I)
                {
                    if (BayPtr[Grid.Index(I, J)])
                    {
                        InlandWrap = I;
                    }
                }
                if (InlandWrap < 0)
                {
                    continue;
                }
                for (int32 I = InlandWrap + 1; I < Grid.Width; ++I)
                {
                    const int32 Index = Grid.Index(I, J);
                    if (DisplayPtr[Index] && !LagoonPtr[Index] && !ProtectPtr[Index])
                    {
                        DropPtr[Index] = 1;
                    }
                }
            }
            bool bDropped = false;
            for (int32 Index = 0; Index < Grid.Count; ++Index)
            {
                if (DropPtr[Index])
                {
                    Kept[Index] = 0;
                    bDropped = true;
                }
            }
            if (!bDropped)
            {
                break;
            }
            FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
        }
    }

    void DropLagoonIslands(const FGrid& Grid, TArray<uint8>& Kept, TArray<uint8>& Shown, const TArray<uint8>& Lagoon, TArray<uint8>& Display, int32 MaxArea)
    {
        RefreshShown(Grid, Lagoon, Display, Shown);
        TArray<uint8> Wash;
        TArray<uint8> Dry;
        Wash.SetNumUninitialized(Grid.Count);
        Dry.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Wash[Index] = (Display[Index] && !Lagoon[Index]) ? 1 : 0;
            Dry[Index] = (!Display[Index] && !Lagoon[Index]) ? 1 : 0;
        }
        TArray<uint8> TouchDry;
        TArray<uint8> TouchLag;
        Dilate4(Grid, Dry, TouchDry, 1);
        Dilate4(Grid, Lagoon, TouchLag, 1);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        bool bDropped = false;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Wash[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            bool bTouchesDry = false;
            bool bTouchesLag = false;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                bTouchesDry = bTouchesDry || TouchDry[Index];
                bTouchesLag = bTouchesLag || TouchLag[Index];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Wash[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (!bTouchesDry && bTouchesLag && Queue.Num() <= MaxArea)
            {
                for (int32 Index : Queue)
                {
                    Kept[Index] = 0;
                    bDropped = true;
                }
            }
        }
        if (bDropped)
        {
            FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
        }
    }

    void DrainLongWashRuns(const FGrid& Grid, TArray<uint8>& Kept, TArray<uint8>& Shown, const TArray<uint8>& Lagoon, TArray<uint8>& Display, int32 WidthKeep, int32 Gate)
    {
        RefreshShown(Grid, Lagoon, Display, Shown);
        bool bDropped = false;
        for (int32 J = 0; J < Grid.Height; ++J)
        {
            int32 I = 0;
            while (I < Grid.Width)
            {
                const int32 Index = Grid.Index(I, J);
                if (!(Display[Index] && !Lagoon[Index]))
                {
                    ++I;
                    continue;
                }
                const int32 I0 = I;
                while (I < Grid.Width && Display[Grid.Index(I, J)] && !Lagoon[Grid.Index(I, J)])
                {
                    ++I;
                }
                if (I - I0 > Gate)
                {
                    for (int32 DropI = I0 + WidthKeep; DropI < I; ++DropI)
                    {
                        Kept[Grid.Index(DropI, J)] = 0;
                        bDropped = true;
                    }
                }
            }
        }
        if (bDropped)
        {
            FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
        }
    }

    void RestoreGeodesicShore(
        const FGrid& Grid,
        const TArray<uint8>& Candidate,
        const TArray<uint8>& Lagoon,
        TArray<uint8>& Kept,
        TArray<uint8>& Shown,
        TArray<uint8>& Display,
        int32 MaxDist)
    {
        RefreshShown(Grid, Lagoon, Display, Shown);
        TArray<uint8> Wash;
        TArray<uint8> Seed;
        TArray<uint8> GrowWalk;
        TArray<uint8> DistWalk;
        Wash.SetNumUninitialized(Grid.Count);
        Seed.SetNumUninitialized(Grid.Count);
        GrowWalk.SetNumUninitialized(Grid.Count);
        DistWalk.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Wash[Index] = (Display[Index] && !Lagoon[Index]) ? 1 : 0;
            Seed[Index] = (Wash[Index] || Shown[Index]) ? 1 : 0;
            GrowWalk[Index] = ((Candidate[Index] && !Lagoon[Index]) || Shown[Index] || Wash[Index]) ? 1 : 0;
            DistWalk[Index] = (Candidate[Index] || Lagoon[Index] || Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Grown;
        Flood8(Grid, Seed, GrowWalk, Grown);
        TArray<int32> Dist;
        Dist8(Grid, Lagoon, DistWalk, Dist);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Lagoon[Index])
            {
                continue;
            }
            const bool bRestore = Candidate[Index] && Grown[Index] && Dist[Index] >= 0 && Dist[Index] <= MaxDist;
            Kept[Index] = (Wash[Index] || bRestore) ? 1 : 0;
        }
        // Flood through every lagoon cell so restored shore beside hidden
        // lagoon stays visible. Display lagoon remains the previously shown set.
        TArray<uint8> WalkKept;
        OrWalk(Grid, Kept, Lagoon, WalkKept);
        TArray<uint8> Flooded;
        Flood8(Grid, Lagoon, WalkKept, Flooded);
        TArray<uint8> DisplayKept;
        DisplayKept.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            DisplayKept[Index] = (Kept[Index] && Flooded[Index]) ? 1 : 0;
        }
        MakeDisplay(Grid, DisplayKept, Shown, Lagoon, Display);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (!Lagoon[Index])
            {
                Kept[Index] = Display[Index];
            }
        }
    }

    void DropUnconnectedWash(
        const FGrid& Grid,
        TArray<uint8>& Kept,
        TArray<uint8>& Shown,
        const TArray<uint8>& Lagoon,
        TArray<uint8>& Display)
    {
        RefreshShown(Grid, Lagoon, Display, Shown);
        TArray<uint8> Wash;
        TArray<uint8> Walk;
        Wash.SetNumUninitialized(Grid.Count);
        Walk.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Wash[Index] = (Display[Index] && !Lagoon[Index]) ? 1 : 0;
            Walk[Index] = (Wash[Index] || Shown[Index]) ? 1 : 0;
        }
        TArray<uint8> Keep;
        Flood8(Grid, Shown, Walk, Keep);
        bool bDropped = false;
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Wash[Index] && !Keep[Index])
            {
                Kept[Index] = 0;
                bDropped = true;
            }
        }
        if (bDropped)
        {
            FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
        }
    }
}

void ApplyConnectedWash(
    int32 Width,
    int32 Height,
    const TArray<float>& Cover,
    const TArray<float>& Depth,
    const TArray<float>& Film,
    const TArray<uint8>& Lagoon,
    TArray<uint8>& Connected)
{
    FGrid Grid;
    Grid.Width = Width;
    Grid.Height = Height;
    Grid.Count = Width * Height;
    if (Connected.Num() != Grid.Count || Lagoon.Num() != Grid.Count)
    {
        return;
    }

    const TArray<uint8> Candidate = Connected;
    DrainTls().Ensure(Grid.Count, Grid.Width, Grid.Height);
    TArray<uint8> Bays;
    LocalBays(Grid, Connected, Lagoon, 16, 80, Bays);
    TArray<uint8> Peeled;
    Peel(Grid, Connected, Lagoon, Bays, 0, 24, Peeled);
    TArray<uint8> Pale;
    // Gerstner film makes the t=0.00 CloseSouth pale pocket about 35 cells, so
    // the old 40-cell floor left that wrap filled. 30 keeps the pocket and still
    // ignores smaller pale flecks.
    PalePockets(Grid, Peeled, Lagoon, Cover, Film, 0.62f, 0.72f, 12, 30, Pale);
    TArray<uint8> Pocket;
    Peel(Grid, Peeled, Lagoon, Pale, 0, 24, Pocket);

    TArray<uint8> Kept = Pocket;
    for (int32 Pass = 0; Pass < 3; ++Pass)
    {
        TArray<uint8> Pockets;
        TArray<uint8> Holes;
        SidedPockets(Grid, Kept, Lagoon, 16, 60, 3, Pockets, Holes);
        TArray<uint8> Before = Kept;
        DrainWashNear(Grid, Kept, Lagoon, Pockets, 16);
        FloodKept(Grid, Lagoon, Kept, Lagoon);
        bool bDropped = false;
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Before[Index] && !Kept[Index])
            {
                bDropped = true;
                break;
            }
        }
        if (!bDropped)
        {
            break;
        }
    }

    TArray<uint8> Pale75;
    PalePockets(Grid, Kept, Lagoon, Cover, Film, 0.75f, 0.82f, 12, 40, Pale75);
    DrainWashNear(Grid, Kept, Lagoon, Pale75, 16);
    FloodKept(Grid, Lagoon, Kept, Lagoon);

    TArray<uint8> Holes;
    TArray<uint8> OpenDry;
    EnclosedHoles(Grid, Kept, Lagoon, Holes, OpenDry);
    TArray<uint8> Small;
    Small.SetNumZeroed(Grid.Count);
    {
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Holes[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Holes[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (Queue.Num() <= 80)
            {
                for (int32 Index : Queue)
                {
                    Small[Index] = 1;
                }
            }
        }
    }
    DrainWashNear(Grid, Kept, Lagoon, Small, 12);
    FloodKept(Grid, Lagoon, Kept, Lagoon);

    TArray<uint8> HolesS;
    TArray<uint8> P60S;
    SidedPockets(Grid, Kept, Lagoon, 16, 60, 3, P60S, HolesS);
    TArray<uint8> NearHoles;
    TArray<uint8> NearP60;
    Dilate4(Grid, HolesS, NearHoles, 20);
    Dilate4(Grid, P60S, NearP60, 24);
    TArray<uint8> Shown;
    Shown.SetNumUninitialized(Grid.Count);
    for (int32 Index = 0; Index < Grid.Count; ++Index)
    {
        const bool bHide = Lagoon[Index] && (NearHoles[Index] || (NearP60[Index] && Depth[Index] < 12.f));
        Shown[Index] = (Lagoon[Index] && !bHide) ? 1 : 0;
    }
    TArray<uint8> Display;
    MakeDisplay(Grid, Kept, Shown, Lagoon, Display);

    auto DrainPockets = [&](int32 MinArea, int32 Radius)
    {
        TArray<uint8> Pockets;
        TArray<uint8> HoleMask;
        SidedPockets(Grid, Display, Shown, 16, MinArea, 3, Pockets, HoleMask);
        DrainWashNear(Grid, Kept, Lagoon, Pockets, Radius);
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    };
    auto DrainGated = [&](int32 MinArea, int32 Radius)
    {
        TArray<uint8> Hidden;
        Hidden.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Hidden[Index] = (Lagoon[Index] && !Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Pockets;
        TArray<uint8> HoleMask;
        SidedPockets(Grid, Display, Shown, 16, MinArea, 3, Pockets, HoleMask);
        TArray<uint8> Keep;
        Keep.SetNumZeroed(Grid.Count);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        TArray<uint8> NearHidden;
        Dilate4(Grid, Hidden, NearHidden, 4);
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Pockets[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            bool bNearHidden = false;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                bNearHidden = bNearHidden || NearHidden[Index];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Pockets[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (bNearHidden)
            {
                for (int32 Index : Queue)
                {
                    Keep[Index] = 1;
                }
            }
        }
        DrainWashNear(Grid, Kept, Lagoon, Keep, Radius);
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    };

    DrainPockets(60, 16);
    DrainGated(20, 16);

    // Far hidden-hole drain.
    {
        TArray<uint8> Hidden;
        Hidden.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
            Hidden[Index] = (Lagoon[Index] && !Display[Index]) ? 1 : 0;
        }
        TArray<uint8> HoleMask;
        TArray<uint8> Open;
        EnclosedHoles(Grid, Display, Shown, HoleMask, Open);
        TArray<uint8> Walk;
        OrWalk(Grid, Display, Shown, Walk);
        TArray<int32> Dist;
        Dist8(Grid, Shown, Walk, Dist);
        TArray<uint8> Keep;
        Keep.SetNumZeroed(Grid.Count);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        TArray<uint8> RingSeen;
        RingSeen.SetNumZeroed(Grid.Count);
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!HoleMask[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            int32 HiddenCount = Hidden[Seed] ? 1 : 0;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (HoleMask[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                        HiddenCount += Hidden[Next] ? 1 : 0;
                    }
                }
            }
            if (Queue.Num() < 80 || float(HiddenCount) / float(Queue.Num()) < 0.5f)
            {
                continue;
            }
            TArray<int32> RingCells;
            TArray<float> RingDist;
            for (int32 HoleIndex : Queue)
            {
                const int32 I0 = HoleIndex % Grid.Width;
                const int32 J0 = HoleIndex / Grid.Width;
                for (int32 DJ = -3; DJ <= 3; ++DJ)
                {
                    const int32 Remain = 3 - FMath::Abs(DJ);
                    for (int32 DI = -Remain; DI <= Remain; ++DI)
                    {
                        const int32 NI = I0 + DI;
                        const int32 NJ = J0 + DJ;
                        if (!Grid.In(NI, NJ))
                        {
                            continue;
                        }
                        const int32 RingIndex = Grid.Index(NI, NJ);
                        if (RingSeen[RingIndex] || !Display[RingIndex] || Lagoon[RingIndex] || Dist[RingIndex] < 0)
                        {
                            continue;
                        }
                        RingSeen[RingIndex] = 1;
                        RingCells.Add(RingIndex);
                        RingDist.Add(float(Dist[RingIndex]));
                    }
                }
            }
            for (int32 RingIndex : RingCells)
            {
                RingSeen[RingIndex] = 0;
            }
            if (Median(RingDist) < 11.f)
            {
                continue;
            }
            for (int32 Index : Queue)
            {
                Keep[Index] = 1;
            }
        }
        DrainWashNear(Grid, Kept, Lagoon, Keep, 16);
        TArray<uint8> NearKeep;
        Dilate4(Grid, Keep, NearKeep, 8);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Shown[Index] && NearKeep[Index])
            {
                Shown[Index] = 0;
            }
        }
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    // Hide lagoon hooks beside hidden-lagoon pockets.
    {
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Hidden;
        Hidden.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Hidden[Index] = (Lagoon[Index] && !Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Pockets;
        TArray<uint8> HoleMask;
        SidedPockets(Grid, Display, Shown, 16, 40, 3, Pockets, HoleMask);
        TArray<uint8> NearHidden;
        Dilate4(Grid, Hidden, NearHidden, 4);
        TArray<uint8> Keep;
        Keep.SetNumZeroed(Grid.Count);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Pockets[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            bool bNear = false;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                bNear = bNear || NearHidden[Index];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Pockets[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (bNear)
            {
                for (int32 Index : Queue)
                {
                    Keep[Index] = 1;
                }
            }
        }
        TArray<uint8> Region;
        Region.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Region[Index] = (Keep[Index] || HoleMask[Index]) ? 1 : 0;
        }
        TArray<uint8> Near;
        Dilate4(Grid, Region, Near, 8);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Shown[Index] && Near[Index])
            {
                Shown[Index] = 0;
            }
        }
        MakeDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    // Drop small wash leftovers that no longer touch shown lagoon.
    {
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Touch;
        Adjacent4(Grid, Shown, Touch);
        TArray<uint8> Leftover;
        Leftover.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Leftover[Index] = (Display[Index] && !Lagoon[Index] && !Touch[Index]) ? 1 : 0;
        }
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Leftover[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Leftover[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (Queue.Num() <= 80)
            {
                for (int32 Index : Queue)
                {
                    Kept[Index] = 0;
                }
            }
        }
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    DrainGated(20, 16);

    // Hide shown lagoon that touches hidden lagoon and not wash.
    {
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Hidden;
        Hidden.SetNumUninitialized(Grid.Count);
        TArray<uint8> Wash;
        Wash.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Hidden[Index] = (Lagoon[Index] && !Display[Index]) ? 1 : 0;
            Wash[Index] = (Display[Index] && !Lagoon[Index]) ? 1 : 0;
        }
        TArray<uint8> TouchHidden;
        TArray<uint8> TouchWash;
        Adjacent4(Grid, Hidden, TouchHidden);
        Adjacent4(Grid, Wash, TouchWash);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Shown[Index] && TouchHidden[Index] && !TouchWash[Index])
            {
                Shown[Index] = 0;
            }
        }
        MakeDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    // Restore deep hidden lagoon components with little dry contact and no wash contact.
    {
        TArray<uint8> Hidden;
        Hidden.SetNumUninitialized(Grid.Count);
        TArray<uint8> Wash;
        Wash.SetNumUninitialized(Grid.Count);
        TArray<uint8> Dry;
        Dry.SetNumUninitialized(Grid.Count);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
            Hidden[Index] = (Lagoon[Index] && !Display[Index]) ? 1 : 0;
            Wash[Index] = (Display[Index] && !Lagoon[Index]) ? 1 : 0;
            Dry[Index] = (!Display[Index] && !Lagoon[Index]) ? 1 : 0;
        }
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Hidden[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Hidden[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            TArray<float> Depths;
            TArray<uint8> Counted;
            Counted.SetNumZeroed(Grid.Count);
            int32 WashTouch = 0;
            int32 DryTouch = 0;
            for (int32 Index : Queue)
            {
                Depths.Add(Depth[Index]);
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Neighbor[4] = {
                    I + 1 < Grid.Width ? Index + 1 : -1,
                    I > 0 ? Index - 1 : -1,
                    J + 1 < Grid.Height ? Index + Grid.Width : -1,
                    J > 0 ? Index - Grid.Width : -1
                };
                for (int32 Next : Neighbor)
                {
                    if (Next < 0 || Hidden[Next] || Counted[Next])
                    {
                        continue;
                    }
                    Counted[Next] = 1;
                    WashTouch += Wash[Next] ? 1 : 0;
                    DryTouch += Dry[Next] ? 1 : 0;
                }
            }
            if (Median(Depths) >= 18.f && DryTouch <= 80 && WashTouch <= 0)
            {
                for (int32 Index : Queue)
                {
                    Shown[Index] = 1;
                }
            }
        }
        MakeDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    // Fill small enclosed holes that still have film or pocket coverage.
    {
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
        TArray<uint8> HoleMask;
        TArray<uint8> Open;
        EnclosedHoles(Grid, Display, Shown, HoleMask, Open);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!HoleMask[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (HoleMask[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (Queue.Num() > 80)
            {
                continue;
            }
            TArray<float> Films;
            bool bCovered = false;
            for (int32 Index : Queue)
            {
                Films.Add(Film[Index]);
                bCovered = bCovered || Pocket[Index] || Lagoon[Index];
            }
            if (Median(Films) < 0.08f && !bCovered)
            {
                continue;
            }
            for (int32 Index : Queue)
            {
                if (Lagoon[Index])
                {
                    Shown[Index] = 1;
                }
                else
                {
                    Kept[Index] = 1;
                }
            }
        }
        TArray<uint8> Walk;
        MakeDisplay(Grid, Kept, Shown, Lagoon, Display);
        OrWalk(Grid, Display, Shown, Walk);
        TArray<uint8> Flooded;
        Flood8(Grid, Shown, Walk, Flooded);
        Display = MoveTemp(Flooded);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Kept[Index] && !Display[Index] && !Lagoon[Index])
            {
                Kept[Index] = 0;
            }
        }
    }

    // Drain wash around small dry bays.
    {
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Pockets;
        TArray<uint8> HoleMask;
        SidedPockets(Grid, Display, Shown, 16, 4, 3, Pockets, HoleMask);
        TArray<uint8> NearDisplay;
        Dilate4(Grid, Display, NearDisplay, 4);
        TArray<uint8> Bay;
        Bay.SetNumZeroed(Grid.Count);
        TArray<uint8> Seen;
        Seen.SetNumZeroed(Grid.Count);
        TArray<int32> Queue;
        TArray<uint8> Grown;
        Grown.SetNumZeroed(Grid.Count);
        TArray<int32> GrowQueue;
        TArray<int32> GrowDist;
        GrowDist.Init(-1, Grid.Count);
        for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
        {
            if (!Pockets[Seed] || Seen[Seed])
            {
                continue;
            }
            Queue.Reset();
            Queue.Add(Seed);
            Seen[Seed] = 1;
            for (int32 Head = 0; Head < Queue.Num(); ++Head)
            {
                const int32 Index = Queue[Head];
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (Pockets[Next] && !Seen[Next])
                    {
                        Seen[Next] = 1;
                        Queue.Add(Next);
                    }
                }
            }
            if (Queue.Num() > 120)
            {
                continue;
            }
            GrowQueue.Reset();
            for (int32 Index : Queue)
            {
                Grown[Index] = 1;
                GrowDist[Index] = 0;
                GrowQueue.Add(Index);
            }
            for (int32 Head = 0; Head < GrowQueue.Num(); ++Head)
            {
                const int32 Index = GrowQueue[Head];
                if (GrowDist[Index] >= 12)
                {
                    continue;
                }
                const int32 I = Index % Grid.Width;
                const int32 J = Index / Grid.Width;
                const int32 Step[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (const int32* Dir : Step)
                {
                    const int32 NI = I + Dir[0];
                    const int32 NJ = J + Dir[1];
                    if (!Grid.In(NI, NJ))
                    {
                        continue;
                    }
                    const int32 Next = Grid.Index(NI, NJ);
                    if (!Grown[Next] && !Display[Next] && NearDisplay[Next])
                    {
                        Grown[Next] = 1;
                        GrowDist[Next] = GrowDist[Index] + 1;
                        GrowQueue.Add(Next);
                    }
                }
            }
            const int32 GrownCount = GrowQueue.Num();
            if (GrownCount > 120)
            {
                for (int32 Index : GrowQueue)
                {
                    Grown[Index] = 0;
                    GrowDist[Index] = -1;
                }
                continue;
            }
            for (int32 Index : GrowQueue)
            {
                Bay[Index] = 1;
                Grown[Index] = 0;
                GrowDist[Index] = -1;
            }
        }
        DrainWashNear(Grid, Kept, Lagoon, Bay, 4);
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    // Restore a short film band beside shown lagoon.
    {
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            Shown[Index] = (Lagoon[Index] && Display[Index]) ? 1 : 0;
        }
        TArray<uint8> Near;
        Dilate4(Grid, Shown, Near, 3);
        for (int32 Index = 0; Index < Grid.Count; ++Index)
        {
            if (Near[Index] && Film[Index] >= 0.20f && !Lagoon[Index] && !Display[Index])
            {
                Kept[Index] = 1;
            }
        }
        FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
    }

    // Drain wrap wash while keeping the lagoon-side shoreline ribbon.
    {
        FDrainTls& Tls = DrainTls();
        Tls.Ensure(Grid.Count, Grid.Width, Grid.Height);
        TArray<uint8> HoleMask;
        TArray<uint8>& WrapOpen = Tls.Buf0;
        TArray<uint8>& Wrap = Tls.Buf1;
        TArray<uint8>& Bay = Tls.Buf2;
        TArray<uint8>& Protect = Tls.Buf3;
        TArray<uint8> Near;
        for (int32 Pass = 0; Pass < 3; ++Pass)
        {
            RefreshShown(Grid, Lagoon, Display, Shown);
            EnclosedHoles(Grid, Display, Shown, HoleMask, WrapOpen);
            BuildWetPrefix(Grid, Display, Tls.RowPref, Tls.ColPref);
            uint8* WrapPtr = Wrap.GetData();
            FMemory::Memzero(WrapPtr, Grid.Count);
            const uint8* OpenPtr = WrapOpen.GetData();
            for (int32 J = 0; J < Grid.Height; ++J)
            {
                for (int32 I = 0; I < Grid.Width; ++I)
                {
                    const int32 Index = Grid.Index(I, J);
                    if (!OpenPtr[Index])
                    {
                        continue;
                    }
                    const bool bSeaward = AnyWetRangePref(Grid, Tls.RowPref, J, I - 8, I);
                    const bool bInland = AnyWetRangePref(Grid, Tls.RowPref, J, I + 1, I + 1 + 8);
                    if (bSeaward && bInland)
                    {
                        WrapPtr[Index] = 1;
                    }
                }
            }
            uint8* BayPtr = Bay.GetData();
            uint8* Seen = Tls.Seen.GetData();
            int32* Queue = Tls.Queue.GetData();
            FMemory::Memzero(BayPtr, Grid.Count);
            FMemory::Memzero(Seen, Grid.Count);
            const int32 GridW = Grid.Width;
            const int32 GridH = Grid.Height;
            for (int32 Seed = 0; Seed < Grid.Count; ++Seed)
            {
                if (!WrapPtr[Seed] || Seen[Seed])
                {
                    continue;
                }
                int32 Tail = 0;
                Queue[Tail++] = Seed;
                Seen[Seed] = 1;
                for (int32 Head = 0; Head < Tail; ++Head)
                {
                    const int32 Index = Queue[Head];
                    const int32 I = Index % GridW;
                    const int32 J = Index / GridW;
                    const int32 Neighbor[4] = {
                        I + 1 < GridW ? Index + 1 : -1,
                        I > 0 ? Index - 1 : -1,
                        J + 1 < GridH ? Index + GridW : -1,
                        J > 0 ? Index - GridW : -1
                    };
                    for (int32 Next : Neighbor)
                    {
                        if (Next >= 0 && WrapPtr[Next] && !Seen[Next])
                        {
                            Seen[Next] = 1;
                            Queue[Tail++] = Next;
                        }
                    }
                }
                if (Tail >= 3 && Tail <= 160)
                {
                    for (int32 Head = 0; Head < Tail; ++Head)
                    {
                        BayPtr[Queue[Head]] = 1;
                    }
                }
            }
            uint8* ProtectPtr = Protect.GetData();
            FMemory::Memzero(ProtectPtr, Grid.Count);
            for (int32 J = 0; J < Grid.Height; ++J)
            {
                int32 I = 0;
                while (I < Grid.Width)
                {
                    if (!Shown[Grid.Index(I, J)])
                    {
                        ++I;
                        continue;
                    }
                    while (I < Grid.Width && Shown[Grid.Index(I, J)])
                    {
                        ++I;
                    }
                    int32 Marked = 0;
                    while (I < Grid.Width && Display[Grid.Index(I, J)] && !Lagoon[Grid.Index(I, J)] && Marked < 5)
                    {
                        ProtectPtr[Grid.Index(I, J)] = 1;
                        ++Marked;
                        ++I;
                    }
                }
            }
            Dilate4(Grid, Bay, Near, 4);
            bool bDropped = false;
            const uint8* NearPtr = Near.GetData();
            for (int32 Index = 0; Index < Grid.Count; ++Index)
            {
                if (Display[Index] && !Lagoon[Index] && NearPtr[Index] && !ProtectPtr[Index])
                {
                    Kept[Index] = 0;
                    bDropped = true;
                }
            }
            if (!bDropped)
            {
                break;
            }
            FinishDisplay(Grid, Kept, Shown, Lagoon, Display);
        }
    }

    // Drop detached display components of 400 cells or fewer.
    DropSmallDisplay(Grid, Kept, Shown, Lagoon, Display, 400);

    // Peel inland wrap arms that stay hooked around open dry pockets.
    PeelWraps(Grid, Kept, Shown, Lagoon, Display);
    DropSmallDisplay(Grid, Kept, Shown, Lagoon, Display, 400);

    // Drop wash islands that touch lagoon and never reach dry beach.
    DropLagoonIslands(Grid, Kept, Shown, Lagoon, Display, 120);
    DropSmallDisplay(Grid, Kept, Shown, Lagoon, Display, 400);

    // Shorten unusually long wash runs so retreating bay fills drain seaward.
    DrainLongWashRuns(Grid, Kept, Shown, Lagoon, Display, 10, 16);
    DropSmallDisplay(Grid, Kept, Shown, Lagoon, Display, 400);

    // Pocket drains can empty connected shoreline wash. Reconstruct only the
    // candidate cells reachable from remaining wash within eight geodesic cells
    // of the lagoon, then drain restored bay fills again. Restoring every
    // lagoon-near candidate reopened wrap wash around hidden lagoon tongues.
    // Do not drop small display fragments here: a 4-connected drop of
    // components <= 400 reopened overhead ribbon gaps.
    RestoreGeodesicShore(Grid, Candidate, Lagoon, Kept, Shown, Display, 8);
    DrainLongWashRuns(Grid, Kept, Shown, Lagoon, Display, 10, 16);
    DropLagoonIslands(Grid, Kept, Shown, Lagoon, Display, 120);
    DropUnconnectedWash(Grid, Kept, Shown, Lagoon, Display);

    Connected = Display;
}
