#pragma once

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceArmSwing.h"
#include "SpaceMetaHuman.h"

namespace SpaceShoulders
{
	// Called on the game thread. Street residents render their pose source.
	// Close residents and the pilot can wear a separate fitted mesh.
	inline const USkeletalMeshComponent* Garment(const USkeletalMeshComponent* Body)
	{
		if (!Body) { return nullptr; }
		static const FName Uniform(TEXT("SpaceCustomUniform"));
		for (const USceneComponent* Part : Body->GetAttachChildren())
		{
			if (Part && Part->ComponentHasTag(Uniform))
			{
				const auto* Clothes = Cast<USkeletalMeshComponent>(Part);
				if (Clothes && Clothes->GetSkeletalMeshAsset()) { return Clothes; }
			}
		}
		return Body;
	}

	inline bool Enabled()
	{
		static const bool Active = !FParse::Param(FCommandLine::Get(),TEXT("LegacyShoulders"));
		return Active;
	}

	inline bool NaturalSwing()
	{
		static const bool Active = !FParse::Param(FCommandLine::Get(),TEXT("PriorArmSwing"));
		return Active && Enabled();
	}

	// Rigid transforms in the same case frame. Read the actual socket on
	// the game thread, never last frame's moving object on the worker.
	struct FLoad
	{
		FTransform Wrist[2];
		double Depth = 0., Side = 0., Height = 0.;

		void Capture(const USkeletalMeshComponent* Body, FName Prop)
		{
			Depth=0.;
			static const FName Small(TEXT("prop_cargo_crate_small")), Large(TEXT("prop_cargo_crate"));
			if (Prop!=Small && Prop!=Large) { return; }
			FSpaceHeldPropMountSpec Spec;
			if (!SpaceMetaHuman::FindHeldPropMountSpec(Prop,Spec)) { return; }
			FName Socket;
			FTransform Mount=SpaceMetaHuman::ResolveHeldPropAttachment(Body,Spec,Socket);
			if (Socket==Spec.AttachBoneOrSocket)
			{
				Mount=Mount*Body->GetSocketTransform(Socket,RTS_ParentBoneSpace);
			}
			Mount.SetScale3D(FVector::OneVector);
			Wrist[1]=Mount.Inverse();
			const FQuat Left=Spec.LeftHandForegripLocalRotDeg.Quaternion();
			const FVector Grip=Spec.LeftHandForegripLocalCm*Spec.RelativeScale;
			const FVector Palm=SpaceMetaHuman::CanonicalHandGripInHandL().GetLocation();
			Wrist[0]=FTransform(Left,Grip-Left.RotateVector(Palm));
			// SM_cargo_cases local bounds in cm, X -52.2..51 and Y -90..95.
			Depth=52.2*Spec.RelativeScale.X;
			Side=2.5*Spec.RelativeScale.Y;
			Height=Grip.Z;
		}
	};

	struct FRig
	{
		FName Mesh, CaseProp;
		FLoad Load;
		FShape Cut;
		bool Active = false;

		void Capture(const USkeletalMeshComponent* Body, bool MetaHuman, FName Prop=NAME_None)
		{
			Active = false;
			if (!Enabled()) { return; }
			const auto* Surface = MetaHuman ? Garment(Body) : Body;
			const USkeletalMesh* Asset = Surface ? Surface->GetSkeletalMeshAsset() : nullptr;
			if (!Asset) { return; }
			if (NaturalSwing() && (Mesh!=Asset->GetFName() || CaseProp!=Prop))
			{
				CaseProp=Prop;
				Load.Capture(Body,Prop);
			}
			if (Mesh != Asset->GetFName())
			{
				Mesh = Asset->GetFName();
				const FString Name = Mesh.ToString();
				Cut = Profile(TCHAR_TO_UTF8(*Name));
				if (Name.StartsWith(TEXT("SK_StreetWear_")))
				{
					// (The same garment, reduced.)
					Cut = Profile(TCHAR_TO_UTF8(*(TEXT("SKM_Orbital_")+Name.Mid(14))));
				}
				if (!MetaHuman && Cut.Chest<=0. && Name.StartsWith(TEXT("SK_")))
				{
					// The full-section street asset shares the single-draw
					// version's skinning and silhouette.
					const FString StreetName = TEXT("SK_Street_")+Name.Mid(3);
					Cut = Profile(TCHAR_TO_UTF8(*StreetName));
				}
			}
			Active = MetaHuman || Cut.Chest>0.;
		}
	};
}
