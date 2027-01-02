#include "ShoreBirdAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"

namespace
{
	void ExtractPose(UAnimSequence* Anim, float Time, FPoseContext& Pose)
	{
		Pose.ResetToRefPose();
		if (!Anim)
		{
			return;
		}
		FAnimationPoseData Data(Pose);
		FAnimExtractContext Extract(Time, false, {}, true);
		Anim->GetAnimationPose(Data, Extract);
	}

	void CopyPose(const FPoseContext& From, FPoseContext& To)
	{
		To.Pose.CopyBonesFrom(From.Pose);
		To.Curve.CopyFrom(From.Curve);
	}
}

void FShoreBirdAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UShoreBirdAnimInstance* Inst = Cast<UShoreBirdAnimInstance>(InAnimInstance))
	{
		IdleAnim = Inst->IdleAnim;
		HopAnim = Inst->HopAnim;
		FlyAnim = Inst->FlyAnim;
		HopWeight = Inst->HopWeight;
		FlyWeight = Inst->FlyWeight;
		IdleTime = Inst->IdleTime;
		HopTime = Inst->HopTime;
		FlyTime = Inst->FlyTime;
	}
}

bool FShoreBirdAnimProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	if (!IdleAnim)
	{
		return true;
	}

	FPoseContext IdlePose(Output);
	ExtractPose(IdleAnim, IdleTime, IdlePose);

	FPoseContext GroundPose(Output);
	if (!HopAnim || HopWeight <= 0.001f)
	{
		CopyPose(IdlePose, GroundPose);
	}
	else if (HopWeight >= 0.999f)
	{
		ExtractPose(HopAnim, HopTime, GroundPose);
	}
	else
	{
		FPoseContext HopPose(Output);
		ExtractPose(HopAnim, HopTime, HopPose);
		FAnimationPoseData IdleData(IdlePose);
		FAnimationPoseData HopData(HopPose);
		FAnimationPoseData GroundData(GroundPose);
		FAnimationRuntime::BlendTwoPosesTogether(IdleData, HopData, 1.f - HopWeight, GroundData);
	}

	if (!FlyAnim || FlyWeight <= 0.001f)
	{
		CopyPose(GroundPose, Output);
		return true;
	}

	FPoseContext FlyPose(Output);
	ExtractPose(FlyAnim, FlyTime, FlyPose);
	if (FlyWeight >= 0.999f)
	{
		CopyPose(FlyPose, Output);
		return true;
	}

	FAnimationPoseData GroundData(GroundPose);
	FAnimationPoseData FlyData(FlyPose);
	FAnimationPoseData OutData(Output);
	FAnimationRuntime::BlendTwoPosesTogether(GroundData, FlyData, 1.f - FlyWeight, OutData);
	return true;
}

void UShoreBirdAnimInstance::Configure(UAnimSequence* InIdle, UAnimSequence* InHop, UAnimSequence* InFly)
{
	IdleAnim = InIdle;
	HopAnim = InHop;
	FlyAnim = InFly;
	IdleTime = HopTime = FlyTime = 0.f;
	HopWeight = FlyWeight = 0.f;
	HopRate = FlyRate = 1.f;
}

void UShoreBirdAnimInstance::SetHopWeight(float Weight)
{
	HopWeight = FMath::Clamp(Weight, 0.f, 1.f);
}

void UShoreBirdAnimInstance::SetFlyWeight(float Weight)
{
	FlyWeight = FMath::Clamp(Weight, 0.f, 1.f);
}

void UShoreBirdAnimInstance::SetHopRate(float Rate)
{
	HopRate = FMath::Max(Rate, 0.05f);
}

void UShoreBirdAnimInstance::SetFlyRate(float Rate)
{
	FlyRate = FMath::Max(Rate, 0.05f);
}

FAnimInstanceProxy* UShoreBirdAnimInstance::CreateAnimInstanceProxy()
{
	return new FShoreBirdAnimProxy(this);
}

void UShoreBirdAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}

void UShoreBirdAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	if (IdleAnim)
	{
		IdleTime = FMath::Fmod(IdleTime + DeltaSeconds, FMath::Max(IdleAnim->GetPlayLength(), 0.01f));
	}
	if (HopAnim)
	{
		HopTime = FMath::Fmod(HopTime + DeltaSeconds * HopRate, FMath::Max(HopAnim->GetPlayLength(), 0.01f));
	}
	if (FlyAnim)
	{
		FlyTime = FMath::Fmod(FlyTime + DeltaSeconds * FlyRate, FMath::Max(FlyAnim->GetPlayLength(), 0.01f));
	}
}
