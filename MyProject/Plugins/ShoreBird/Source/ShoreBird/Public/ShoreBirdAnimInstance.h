#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "ShoreBirdAnimInstance.generated.h"

class UAnimSequence;

/** Blends shore-bird idle, hop and fly without restarting clips. */
struct FShoreBirdAnimProxy : public FAnimInstanceProxy
{
	FShoreBirdAnimProxy() = default;
	explicit FShoreBirdAnimProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	UAnimSequence* IdleAnim = nullptr;
	UAnimSequence* HopAnim = nullptr;
	UAnimSequence* FlyAnim = nullptr;
	float HopWeight = 0.f;
	float FlyWeight = 0.f;
	float IdleTime = 0.f;
	float HopTime = 0.f;
	float FlyTime = 0.f;
};

UCLASS()
class SHOREBIRD_API UShoreBirdAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Configure(UAnimSequence* InIdle, UAnimSequence* InHop, UAnimSequence* InFly);
	void SetHopWeight(float Weight);
	void SetFlyWeight(float Weight);
	void SetHopRate(float Rate);
	void SetFlyRate(float Rate);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> HopAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> FlyAnim;

	float HopWeight = 0.f;
	float FlyWeight = 0.f;
	float HopRate = 1.f;
	float FlyRate = 1.f;
	float IdleTime = 0.f;
	float HopTime = 0.f;
	float FlyTime = 0.f;

	friend struct FShoreBirdAnimProxy;
};
