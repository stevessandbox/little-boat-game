#pragma once

#include "CoreMinimal.h"

/** Post-process the lagoon connectivity mask so wash stays joined to the lagoon. */
void ApplyConnectedWash(
    int32 Width,
    int32 Height,
    const TArray<float>& Cover,
    const TArray<float>& Depth,
    const TArray<float>& Film,
    const TArray<uint8>& Lagoon,
    TArray<uint8>& Connected);
