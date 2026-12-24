#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SailorStudioActor.generated.h"

class UProceduralMeshComponent;

/** Neutral inspection floor and backdrop built as procedural meshes. */
UCLASS()
class SAILORPROTOTYPE_API ASailorStudioActor : public AActor
{
	GENERATED_BODY()

public:
	ASailorStudioActor();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	UFUNCTION(BlueprintCallable, Category = "Sailor")
	void RebuildStudio();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> FloorMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sailor")
	TObjectPtr<UProceduralMeshComponent> BackdropMesh;
};
