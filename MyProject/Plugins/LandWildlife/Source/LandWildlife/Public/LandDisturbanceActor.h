#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LandDisturbanceActor.generated.h"

class UStaticMeshComponent;

/** Development-only moving disturbance. Tagged so wildlife can notice it. */
UCLASS()
class LANDWILDLIFE_API ALandDisturbanceActor : public AActor
{
	GENERATED_BODY()
public:
	ALandDisturbanceActor();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") FVector Start = FVector(-3200, 1800, 80);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") FVector End = FVector(-600, 1800, 80);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") float Speed = 180.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") float Radius = 160.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") bool bAutoStart = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") float AutoStartDelay = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") bool bLoop = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disturbance") bool bShowMarker = true;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "Disturbance") void StartPass();
	UFUNCTION(BlueprintCallable, Category = "Disturbance") void StopPass();
	UFUNCTION(BlueprintPure, Category = "Disturbance") bool IsMoving() const { return bMoving; }

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Marker;
	bool bMoving = false;
	float DelayLeft = 0.f;
	FVector Target = FVector::ZeroVector;
};
