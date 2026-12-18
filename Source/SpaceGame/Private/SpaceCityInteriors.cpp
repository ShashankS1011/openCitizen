#include "SpaceCityInteriors.h"

#include "Algo/Sort.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	bool ReadJsonNumber(const TSharedPtr<FJsonValue>& InVal, double& OutNum)
	{
		if (!InVal.IsValid() || InVal->Type != EJson::Number)
		{
			return false;
		}
		const double Parsed = InVal->AsNumber();
		if (!FMath::IsFinite(Parsed))
		{
			return false;
		}
		OutNum = Parsed;
		return true;
	}

	bool ReadVec3(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector& OutVec)
	{
		if (!InObj.IsValid())
		{
			return false;
		}
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (!InObj->TryGetArrayField(InField, ArrPtr) || !ArrPtr || ArrPtr->Num() < 3)
		{
			return false;
		}
		double X = 0.0;
		double Y = 0.0;
		double Z = 0.0;
		if (!ReadJsonNumber((*ArrPtr)[0], X) || !ReadJsonNumber((*ArrPtr)[1], Y) || !ReadJsonNumber((*ArrPtr)[2], Z))
		{
			return false;
		}
		OutVec = FVector(X, Y, Z);
		return true;
	}

	bool ReadBox6(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FBox& OutBox)
	{
		if (!InObj.IsValid())
		{
			return false;
		}
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (!InObj->TryGetArrayField(InField, ArrPtr) || !ArrPtr || ArrPtr->Num() < 6)
		{
			return false;
		}
		double Vals[6] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
		for (int32 CompIdx = 0; CompIdx < 6; ++CompIdx)
		{
			if (!ReadJsonNumber((*ArrPtr)[CompIdx], Vals[CompIdx]))
			{
				return false;
			}
		}
		OutBox = FBox(
			FVector(FMath::Min(Vals[0], Vals[3]), FMath::Min(Vals[1], Vals[4]), FMath::Min(Vals[2], Vals[5])),
			FVector(FMath::Max(Vals[0], Vals[3]), FMath::Max(Vals[1], Vals[4]), FMath::Max(Vals[2], Vals[5])));
		return true;
	}

	bool ReadInt32Field(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, int32& OutInt)
	{
		if (!InObj.IsValid())
		{
			return false;
		}
		double RawNum = 0.0;
		if (!InObj->TryGetNumberField(InField, RawNum) || !FMath::IsFinite(RawNum))
		{
			return false;
		}
		OutInt = FMath::RoundToInt32(RawNum);
		return true;
	}

	/** Optional V2/Envelope JSON helpers (never fail V1 manifests that omit optional fields). */
	bool ReadOptString(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FString& OutStr)
	{
		return InObj.IsValid() && InField && InObj->TryGetStringField(FStringView(InField), OutStr);
	}

	bool ReadOptNumber(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, double& OutNum)
	{
		if (!InObj.IsValid() || !InField)
		{
			return false;
		}
		double Parsed = 0.0;
		if (!InObj->TryGetNumberField(FStringView(InField), Parsed) || !FMath::IsFinite(Parsed))
		{
			return false;
		}
		OutNum = Parsed;
		return true;
	}

	bool ReadOptBool(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, bool& OutBool)
	{
		return InObj.IsValid() && InField && InObj->TryGetBoolField(FStringView(InField), OutBool);
	}

	bool ReadOptObject(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, TSharedPtr<FJsonObject>& OutObj)
	{
		const TSharedPtr<FJsonObject>* ObjPtr = nullptr;
		if (InObj.IsValid() && InField && InObj->TryGetObjectField(FStringView(InField), ObjPtr) && ObjPtr && ObjPtr->IsValid())
		{
			OutObj = *ObjPtr;
			return true;
		}
		return false;
	}

	bool ReadOptArray(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, const TArray<TSharedPtr<FJsonValue>>*& OutArr)
	{
		return InObj.IsValid() && InField && InObj->TryGetArrayField(FStringView(InField), OutArr) && OutArr != nullptr;
	}

	bool ReadOptVec3(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector& OutVec)
	{
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (!ReadOptArray(InObj, InField, ArrPtr) || !ArrPtr || ArrPtr->Num() < 3)
		{
			return false;
		}
		double X = 0.0;
		double Y = 0.0;
		double Z = 0.0;
		if (!ReadJsonNumber((*ArrPtr)[0], X) || !ReadJsonNumber((*ArrPtr)[1], Y) || !ReadJsonNumber((*ArrPtr)[2], Z))
		{
			return false;
		}
		OutVec = FVector(X, Y, Z);
		return true;
	}

	bool ReadOptLinearColorRgb(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FLinearColor& OutColor)
	{
		FVector RgbVec = FVector::ZeroVector;
		if (!ReadOptVec3(InObj, InField, RgbVec))
		{
			return false;
		}
		OutColor = FLinearColor(
			FMath::Clamp(static_cast<float>(RgbVec.X), 0.0f, 1.0f),
			FMath::Clamp(static_cast<float>(RgbVec.Y), 0.0f, 1.0f),
			FMath::Clamp(static_cast<float>(RgbVec.Z), 0.0f, 1.0f),
			1.0f);
		return true;
	}

	FString ExtractPortalKind(const FString& InRoomTopology)
	{
		const FString Trimmed = InRoomTopology.TrimStartAndEnd();
		if (Trimmed.IsEmpty())
		{
			return FString();
		}
		const int32 ArrowIdx = Trimmed.Find(TEXT("->"));
		if (ArrowIdx == INDEX_NONE)
		{
			return Trimmed;
		}
		return Trimmed.Left(ArrowIdx).TrimStartAndEnd();
	}

	FVector ComputeSeedWorldCenter(
		const FVector& InDoorWorldPosM,
		const FVector& InDoorOutwardNormal,
		const FVector& InFootprintM,
		const double InBaseZM)
	{
		const double LenSq2D =
			InDoorOutwardNormal.X * InDoorOutwardNormal.X
			+ InDoorOutwardNormal.Y * InDoorOutwardNormal.Y;
		double OutX = 0.0;
		double OutY = -1.0;
		if (LenSq2D > 1.0e-8)
		{
			const double InvLen = 1.0 / FMath::Sqrt(LenSq2D);
			OutX = InDoorOutwardNormal.X * InvLen;
			OutY = InDoorOutwardNormal.Y * InvLen;
		}
		const double HalfDepthM = 0.5 * FMath::Max(InFootprintM.Y, 0.0);
		return FVector(
			InDoorWorldPosM.X - OutX * HalfDepthM,
			InDoorWorldPosM.Y - OutY * HalfDepthM,
			InBaseZM);
	}

	bool ParseElevatorRef(const TSharedPtr<FJsonObject>& InElevObj, FSpaceCityInteriorElevatorRef& OutElev)
	{
		if (!InElevObj.IsValid())
		{
			return false;
		}
		OutElev = FSpaceCityInteriorElevatorRef();
		InElevObj->TryGetStringField(TEXT("shaft_id"), OutElev.ShaftId);
		InElevObj->TryGetStringField(TEXT("domain"), OutElev.Domain);
		InElevObj->TryGetStringField(TEXT("style"), OutElev.Style);
		ReadVec3(InElevObj, TEXT("cab_pos"), OutElev.CabPosM);
		InElevObj->TryGetNumberField(TEXT("cab_yaw_deg"), OutElev.CabYawDeg);
		const TArray<TSharedPtr<FJsonValue>>* NamedStops = nullptr;
		if (InElevObj->TryGetArrayField(TEXT("stops"), NamedStops))
		{
			for (const auto& Value : *NamedStops)
			{
				FString Label;
				const TSharedPtr<FJsonObject>* Stop = nullptr;
				if (Value && Value->TryGetObject(Stop)) { (*Stop)->TryGetStringField(TEXT("label"), Label); }
				OutElev.StopLabels.Add(MoveTemp(Label));
			}
		}
		InElevObj->TryGetNumberField(TEXT("speed_mps"), OutElev.SpeedMps);
		InElevObj->TryGetStringField(TEXT("cab_ue_static_mesh"), OutElev.CabStaticMeshPath);

		const TArray<TSharedPtr<FJsonValue>>* StopsZArr = nullptr;
		if (InElevObj->TryGetArrayField(TEXT("stops_z_m"), StopsZArr) && StopsZArr)
		{
			OutElev.StopsZM.Reserve(StopsZArr->Num());
			for (int32 StopIdx = 0; StopIdx < StopsZArr->Num(); ++StopIdx)
			{
				double StopZ = 0.0;
				if (ReadJsonNumber((*StopsZArr)[StopIdx], StopZ))
				{
					OutElev.StopsZM.Add(StopZ);
				}
			}
		}

		// Fallback to detailed stops[] array if compact stops_z_m was omitted.
		if (OutElev.StopsZM.IsEmpty())
		{
			const TArray<TSharedPtr<FJsonValue>>* StopsArr = nullptr;
			if (InElevObj->TryGetArrayField(TEXT("stops"), StopsArr) && StopsArr)
			{
				OutElev.StopsZM.Reserve(StopsArr->Num());
				for (int32 StopIdx = 0; StopIdx < StopsArr->Num(); ++StopIdx)
				{
					const TSharedPtr<FJsonObject> StopObj =
						(*StopsArr)[StopIdx].IsValid() ? (*StopsArr)[StopIdx]->AsObject() : nullptr;
					double StopZ = 0.0;
					if (StopObj.IsValid() && StopObj->TryGetNumberField(TEXT("z_m"), StopZ) && FMath::IsFinite(StopZ))
					{
						OutElev.StopsZM.Add(StopZ);
					}
				}
			}
		}

		return !OutElev.ShaftId.IsEmpty();
	}

	bool ParseRoom(const TSharedPtr<FJsonObject>& InRoomObj, FSpaceCityInteriorRoom& OutRoom)
	{
		if (!InRoomObj.IsValid())
		{
			return false;
		}
		OutRoom = FSpaceCityInteriorRoom();
		InRoomObj->TryGetStringField(TEXT("room_id"), OutRoom.RoomId);
		InRoomObj->TryGetStringField(TEXT("role"), OutRoom.Role);
		ReadInt32Field(InRoomObj, TEXT("floor_idx"), OutRoom.FloorIndex);
		InRoomObj->TryGetBoolField(TEXT("is_subterranean"), OutRoom.bIsSubterranean);
		ReadBox6(InRoomObj, TEXT("local_aabb"), OutRoom.LocalBoundsM);
		InRoomObj->TryGetStringField(TEXT("ue_static_mesh"), OutRoom.StaticMeshPath);
		InRoomObj->TryGetStringField(TEXT("material_palette"), OutRoom.MaterialPalette);
		InRoomObj->TryGetStringField(TEXT("floor_material"), OutRoom.FloorMaterial);

		// Parse per-room lighting{} palette (kelvin, color_rgb, accent_rgb, lumens + optional task_rgb/task_kelvin/task_lumens).
		const TSharedPtr<FJsonObject>* LightingObjPtr = nullptr;
		if (InRoomObj->TryGetObjectField(TEXT("lighting"), LightingObjPtr)
			&& LightingObjPtr
			&& LightingObjPtr->IsValid())
		{
			const TSharedPtr<FJsonObject>& LightObj = *LightingObjPtr;
			OutRoom.bHasLighting = true;
			ReadOptNumber(LightObj, TEXT("kelvin"), OutRoom.LightKelvin);
			ReadOptNumber(LightObj, TEXT("lumens"), OutRoom.LightLumens);
			ReadOptLinearColorRgb(LightObj, TEXT("color_rgb"), OutRoom.LightColorRgb);
			ReadOptLinearColorRgb(LightObj, TEXT("accent_rgb"), OutRoom.LightAccentRgb);
			if (ReadOptLinearColorRgb(LightObj, TEXT("task_rgb"), OutRoom.LightTaskRgb))
			{
				OutRoom.bHasTaskLighting = true;
			}
			if (ReadOptNumber(LightObj, TEXT("task_kelvin"), OutRoom.LightTaskKelvin))
			{
				OutRoom.bHasTaskLighting = true;
			}
			if (ReadOptNumber(LightObj, TEXT("task_lumens"), OutRoom.LightTaskLumens))
			{
				OutRoom.bHasTaskLighting = true;
			}
		}

		return !OutRoom.RoomId.IsEmpty();
	}

	bool ParseBuildingEnvelope(
		const TSharedPtr<FJsonObject>& InEnvObj,
		const FSpaceCityBuildingInterior& InBldg,
		FSpaceCityBuildingEnvelope& OutEnv)
	{
		if (!InEnvObj.IsValid())
		{
			return false;
		}
		OutEnv = FSpaceCityBuildingEnvelope();
		ReadOptString(InEnvObj, TEXT("schema"), OutEnv.Schema);
		ReadOptNumber(InEnvObj, TEXT("slab_thickness_m"), OutEnv.SlabThicknessM);
		ReadOptNumber(InEnvObj, TEXT("roof_clearance_m"), OutEnv.RoofClearanceM);
		ReadOptNumber(InEnvObj, TEXT("roof_z_m"), OutEnv.RoofZM);
		ReadOptNumber(InEnvObj, TEXT("max_interior_ceiling_z_m"), OutEnv.MaxInteriorCeilingZM);

		const TArray<TSharedPtr<FJsonValue>>* FpArr = nullptr;
		if (ReadOptArray(InEnvObj, TEXT("footprint_xy_m"), FpArr) && FpArr && FpArr->Num() >= 4)
		{
			double X0 = 0.0;
			double Y0 = 0.0;
			double X1 = 0.0;
			double Y1 = 0.0;
			if (ReadJsonNumber((*FpArr)[0], X0) && ReadJsonNumber((*FpArr)[1], Y0)
				&& ReadJsonNumber((*FpArr)[2], X1) && ReadJsonNumber((*FpArr)[3], Y1))
			{
				OutEnv.FootprintMinXYM = FVector2D(FMath::Min(X0, X1), FMath::Min(Y0, Y1));
				OutEnv.FootprintMaxXYM = FVector2D(FMath::Max(X0, X1), FMath::Max(Y0, Y1));
			}
		}

		const TArray<TSharedPtr<FJsonValue>>* StoryArr = nullptr;
		if (ReadOptArray(InEnvObj, TEXT("story_z_levels_m"), StoryArr) && StoryArr)
		{
			OutEnv.StoryZLevelsM.Reserve(StoryArr->Num());
			for (const TSharedPtr<FJsonValue>& ZVal : *StoryArr)
			{
				double ZLevel = 0.0;
				if (ReadJsonNumber(ZVal, ZLevel))
				{
					OutEnv.StoryZLevelsM.Add(ZLevel);
				}
			}
		}

		// Parse rooftop_pad_anchor{x, y, roof_z_m, radius_m, valid, world_pos}.
		TSharedPtr<FJsonObject> PadObj;
		if (ReadOptObject(InEnvObj, TEXT("rooftop_pad_anchor"), PadObj))
		{
			double PadX = 0.0;
			double PadY = 0.0;
			double PadZ = OutEnv.RoofZM;
			ReadOptNumber(PadObj, TEXT("x"), PadX);
			ReadOptNumber(PadObj, TEXT("y"), PadY);
			ReadOptNumber(PadObj, TEXT("roof_z_m"), PadZ);
			ReadOptNumber(PadObj, TEXT("radius_m"), OutEnv.RooftopPadRadiusM);
			ReadOptBool(PadObj, TEXT("valid"), OutEnv.bHasRooftopPadAnchor);
			OutEnv.RooftopPadCenterM = FVector(PadX, PadY, PadZ);
			if (!ReadOptVec3(PadObj, TEXT("world_pos"), OutEnv.RooftopPadWorldPosM))
			{
				OutEnv.RooftopPadWorldPosM = InBldg.BuildingLocalToSiteM(OutEnv.RooftopPadCenterM);
			}
		}

		// Parse elevator_shaft_xy{present, x, y, half_w, half_d, bottom_z, roof_z_m, world_center}.
		TSharedPtr<FJsonObject> ShaftObj;
		if (ReadOptObject(InEnvObj, TEXT("elevator_shaft_xy"), ShaftObj))
		{
			double Sx = 0.0;
			double Sy = 0.0;
			ReadOptBool(ShaftObj, TEXT("present"), OutEnv.ElevatorShaftXY.bPresent);
			ReadOptNumber(ShaftObj, TEXT("x"), Sx);
			ReadOptNumber(ShaftObj, TEXT("y"), Sy);
			OutEnv.ElevatorShaftXY.CenterXYM = FVector2D(Sx, Sy);
			ReadOptNumber(ShaftObj, TEXT("half_w"), OutEnv.ElevatorShaftXY.HalfWidthM);
			ReadOptNumber(ShaftObj, TEXT("half_d"), OutEnv.ElevatorShaftXY.HalfDepthM);
			ReadOptNumber(ShaftObj, TEXT("bottom_z"), OutEnv.ElevatorShaftXY.BottomZM);
			ReadOptNumber(ShaftObj, TEXT("roof_z_m"), OutEnv.ElevatorShaftXY.RoofZM);
			if (!ReadOptVec3(ShaftObj, TEXT("world_center"), OutEnv.ElevatorShaftXY.WorldCenterM))
			{
				OutEnv.ElevatorShaftXY.WorldCenterM = InBldg.BuildingLocalToSiteM(FVector(Sx, Sy, OutEnv.ElevatorShaftXY.RoofZM));
			}
		}

		const TArray<TSharedPtr<FJsonValue>>* OpenArr = nullptr;
		if (ReadOptArray(InEnvObj, TEXT("open_facade_sides"), OpenArr) && OpenArr)
		{
			OutEnv.OpenFacadeSides.Reserve(OpenArr->Num());
			for (const TSharedPtr<FJsonValue>& SideVal : *OpenArr)
			{
				if (SideVal.IsValid() && SideVal->Type == EJson::String)
				{
					OutEnv.OpenFacadeSides.Add(SideVal->AsString());
				}
			}
		}

		const TArray<TSharedPtr<FJsonValue>>* PartyArr = nullptr;
		if (ReadOptArray(InEnvObj, TEXT("party_wall_sides"), PartyArr) && PartyArr)
		{
			OutEnv.PartyWallSides.Reserve(PartyArr->Num());
			for (const TSharedPtr<FJsonValue>& SideVal : *PartyArr)
			{
				if (SideVal.IsValid() && SideVal->Type == EJson::String)
				{
					OutEnv.PartyWallSides.Add(SideVal->AsString());
				}
			}
		}

		// Parse street_door_anchors[].
		const TArray<TSharedPtr<FJsonValue>>* DoorsArr = nullptr;
		if (ReadOptArray(InEnvObj, TEXT("street_door_anchors"), DoorsArr) && DoorsArr)
		{
			OutEnv.StreetDoors.Reserve(DoorsArr->Num());
			for (const TSharedPtr<FJsonValue>& DoorVal : *DoorsArr)
			{
				const TSharedPtr<FJsonObject> DoorObj =
					(DoorVal.IsValid() && DoorVal->Type == EJson::Object) ? DoorVal->AsObject() : nullptr;
				if (!DoorObj.IsValid())
				{
					continue;
				}
				FSpaceCityEnvelopeStreetDoor Sd;
				ReadOptString(DoorObj, TEXT("wall_side"), Sd.WallSide);
				ReadOptVec3(DoorObj, TEXT("local_pos"), Sd.LocalPosM);
				ReadOptVec3(DoorObj, TEXT("local_normal"), Sd.LocalNormal);
				if (!ReadOptVec3(DoorObj, TEXT("world_pos"), Sd.WorldPosM))
				{
					Sd.WorldPosM = InBldg.BuildingLocalToSiteM(Sd.LocalPosM);
				}
				ReadOptVec3(DoorObj, TEXT("world_normal"), Sd.WorldNormal);
				ReadOptNumber(DoorObj, TEXT("width_m"), Sd.WidthM);
				ReadOptNumber(DoorObj, TEXT("height_m"), Sd.HeightM);
				ReadOptBool(DoorObj, TEXT("verified_open"), Sd.bVerifiedOpen);
				OutEnv.StreetDoors.Add(MoveTemp(Sd));
			}
		}

		// Parse exterior_window_bays[].
		const TArray<TSharedPtr<FJsonValue>>* WinArr = nullptr;
		if (ReadOptArray(InEnvObj, TEXT("exterior_window_bays"), WinArr) && WinArr)
		{
			OutEnv.WindowBays.Reserve(WinArr->Num());
			for (const TSharedPtr<FJsonValue>& WinVal : *WinArr)
			{
				const TSharedPtr<FJsonObject> WinObj =
					(WinVal.IsValid() && WinVal->Type == EJson::Object) ? WinVal->AsObject() : nullptr;
				if (!WinObj.IsValid())
				{
					continue;
				}
				FSpaceCityEnvelopeWindowBay Bay;
				ReadOptString(WinObj, TEXT("wall_side"), Bay.WallSide);
				double FloorNum = 0.0;
				if (ReadOptNumber(WinObj, TEXT("floor_idx"), FloorNum))
				{
					Bay.FloorIndex = FMath::RoundToInt32(FloorNum);
				}
				ReadOptVec3(WinObj, TEXT("center_local_m"), Bay.CenterLocalM);
				ReadOptNumber(WinObj, TEXT("width_m"), Bay.WidthM);
				ReadOptNumber(WinObj, TEXT("sill_z_m"), Bay.SillZM);
				ReadOptNumber(WinObj, TEXT("head_z_m"), Bay.HeadZM);
				OutEnv.WindowBays.Add(MoveTemp(Bay));
			}
		}

		OutEnv.bValid = (OutEnv.RoofZM > 0.0) || !OutEnv.StreetDoors.IsEmpty() || !OutEnv.WindowBays.IsEmpty();
		return OutEnv.bValid;
	}

	bool ParseInteriorWall(const TSharedPtr<FJsonObject>& InWallObj, FSpaceCityInteriorWall& OutWall)
	{
		if (!InWallObj.IsValid())
		{
			return false;
		}
		OutWall = FSpaceCityInteriorWall();
		InWallObj->TryGetStringField(TEXT("wall_id"), OutWall.WallId);
		ReadInt32Field(InWallObj, TEXT("floor_idx"), OutWall.FloorIndex);
		InWallObj->TryGetStringField(TEXT("axis"), OutWall.Axis);
		InWallObj->TryGetNumberField(TEXT("fixed_coord"), OutWall.FixedCoordM);
		InWallObj->TryGetNumberField(TEXT("span_min"), OutWall.SpanMinM);
		InWallObj->TryGetNumberField(TEXT("span_max"), OutWall.SpanMaxM);
		InWallObj->TryGetNumberField(TEXT("z0"), OutWall.Z0M);
		InWallObj->TryGetNumberField(TEXT("z1"), OutWall.Z1M);
		InWallObj->TryGetNumberField(TEXT("thickness_m"), OutWall.ThicknessM);
		InWallObj->TryGetStringField(TEXT("wall_type"), OutWall.WallType);
		InWallObj->TryGetStringField(TEXT("frame_style"), OutWall.FrameStyle);
		ReadVec3(InWallObj, TEXT("world_start"), OutWall.WorldStartM);
		ReadVec3(InWallObj, TEXT("world_end"), OutWall.WorldEndM);
		const TArray<TSharedPtr<FJsonValue>>* WallDoorsArr = nullptr;
		if (InWallObj->TryGetArrayField(TEXT("doorways"), WallDoorsArr) && WallDoorsArr)
		{
			OutWall.Doorways.Reserve(WallDoorsArr->Num());
			for (const TSharedPtr<FJsonValue>& DwVal : *WallDoorsArr)
			{
				const TSharedPtr<FJsonObject> DwObj = DwVal.IsValid() ? DwVal->AsObject() : nullptr;
				if (!DwObj.IsValid())
				{
					continue;
				}
				FSpaceCityInteriorWallDoorway Dw;
				DwObj->TryGetStringField(TEXT("door_id"), Dw.DoorId);
				DwObj->TryGetNumberField(TEXT("center"), Dw.CenterM);
				DwObj->TryGetNumberField(TEXT("width_m"), Dw.WidthM);
				DwObj->TryGetNumberField(TEXT("height_m"), Dw.HeightM);
				DwObj->TryGetStringField(TEXT("frame_style"), Dw.FrameStyle);
				DwObj->TryGetStringField(TEXT("leaf_state"), Dw.LeafState);
				DwObj->TryGetNumberField(TEXT("swing_sign"), Dw.SwingSign);
				OutWall.Doorways.Add(MoveTemp(Dw));
			}
		}
		return !OutWall.WallId.IsEmpty();
	}

	bool ParseInteriorDoor(const TSharedPtr<FJsonObject>& InDoorObj, FSpaceCityInteriorDoor& OutDoor)
	{
		if (!InDoorObj.IsValid())
		{
			return false;
		}
		OutDoor = FSpaceCityInteriorDoor();
		InDoorObj->TryGetStringField(TEXT("door_id"), OutDoor.DoorId);
		InDoorObj->TryGetStringField(TEXT("wall_id"), OutDoor.WallId);
		ReadInt32Field(InDoorObj, TEXT("floor_idx"), OutDoor.FloorIndex);
		ReadVec3(InDoorObj, TEXT("local_pos"), OutDoor.LocalPosM);
		ReadVec3(InDoorObj, TEXT("world_pos"), OutDoor.WorldPosM);
		ReadVec3(InDoorObj, TEXT("world_normal"), OutDoor.WorldNormal);
		InDoorObj->TryGetNumberField(TEXT("width_m"), OutDoor.WidthM);
		InDoorObj->TryGetNumberField(TEXT("height_m"), OutDoor.HeightM);
		InDoorObj->TryGetStringField(TEXT("frame_style"), OutDoor.FrameStyle);
		InDoorObj->TryGetStringField(TEXT("leaf_state"), OutDoor.LeafState);
		InDoorObj->TryGetNumberField(TEXT("swing_sign"), OutDoor.SwingSign);
		InDoorObj->TryGetBoolField(TEXT("is_open_arch"), OutDoor.bIsOpenArch);
		return !OutDoor.DoorId.IsEmpty();
	}

	bool ParseInteriorProp(const TSharedPtr<FJsonObject>& InPropObj, FSpaceCityInteriorProp& OutProp)
	{
		if (!InPropObj.IsValid())
		{
			return false;
		}
		OutProp = FSpaceCityInteriorProp();
		InPropObj->TryGetStringField(TEXT("prop_id"), OutProp.PropId);
		InPropObj->TryGetStringField(TEXT("room_id"), OutProp.RoomId);
		InPropObj->TryGetStringField(TEXT("room_role"), OutProp.RoomRole);
		ReadInt32Field(InPropObj, TEXT("floor_idx"), OutProp.FloorIndex);
		InPropObj->TryGetStringField(TEXT("part_id"), OutProp.PartId);
		InPropObj->TryGetStringField(TEXT("category"), OutProp.Category);
		InPropObj->TryGetStringField(TEXT("glb_rel"), OutProp.GlbRel);
		InPropObj->TryGetStringField(TEXT("theme"), OutProp.Theme);
		InPropObj->TryGetNumberField(TEXT("scale"), OutProp.Scale);
		ReadVec3(InPropObj, TEXT("local_pos"), OutProp.LocalPosM);
		ReadBox6(InPropObj, TEXT("local_aabb"), OutProp.LocalBoundsM);
		ReadVec3(InPropObj, TEXT("world_pos"), OutProp.WorldPosM);
		InPropObj->TryGetNumberField(TEXT("yaw_deg"), OutProp.YawDeg);
		return !OutProp.PropId.IsEmpty();
	}

	bool IsEmissiveArchDetailToken(const FString& InKind, const FString& InMatKey)
	{
		if (InKind.Equals(TEXT("ceiling_light_cove"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("hanging_pendant"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("hanging_lantern"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("task_pool_sconce"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("wall_monitor"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("wall_neon_sign"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("strip_light"), ESearchCase::IgnoreCase)
			|| InKind.Equals(TEXT("neon_tube"), ESearchCase::IgnoreCase))
		{
			return true;
		}
		if (InMatKey.IsEmpty())
		{
			return false;
		}
		return InMatKey.Contains(TEXT("lantern"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("pendant"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("cove"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("tube"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("highbay"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("task_pool"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("neon"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("monitor"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("datapad_screen"), ESearchCase::IgnoreCase)
			|| InMatKey.Contains(TEXT("emissive"), ESearchCase::IgnoreCase);
	}

	bool ParseArchDetail(
		const TSharedPtr<FJsonObject>& InDetailObj,
		const FSpaceCityBuildingInterior& InBldg,
		FSpaceCityInteriorArchDetail& OutDetail)
	{
		if (!InDetailObj.IsValid())
		{
			return false;
		}
		OutDetail = FSpaceCityInteriorArchDetail();
		InDetailObj->TryGetStringField(TEXT("detail_id"), OutDetail.DetailId);
		InDetailObj->TryGetStringField(TEXT("kind"), OutDetail.Kind);
		if (OutDetail.Kind.IsEmpty())
		{
			return false;
		}
		if (!InDetailObj->TryGetStringField(TEXT("material"), OutDetail.MaterialKey) || OutDetail.MaterialKey.IsEmpty())
		{
			InDetailObj->TryGetStringField(TEXT("mat"), OutDetail.MaterialKey);
		}
		InDetailObj->TryGetStringField(TEXT("room_id"), OutDetail.RoomId);
		ReadInt32Field(InDetailObj, TEXT("floor_idx"), OutDetail.FloorIndex);

		const bool bHasLocalCenter = ReadVec3(InDetailObj, TEXT("local_center"), OutDetail.LocalCenterM);
		const bool bHasSize = ReadVec3(InDetailObj, TEXT("size_m"), OutDetail.SizeM);
		const bool bHasLocalBox = ReadBox6(InDetailObj, TEXT("local_aabb"), OutDetail.LocalBoundsM);

		if (bHasLocalBox && OutDetail.LocalBoundsM.IsValid)
		{
			if (!bHasLocalCenter)
			{
				OutDetail.LocalCenterM = OutDetail.LocalBoundsM.GetCenter();
			}
			if (!bHasSize)
			{
				OutDetail.SizeM = OutDetail.LocalBoundsM.GetSize();
			}
		}
		else if (bHasLocalCenter && bHasSize)
		{
			const FVector HalfM(
				0.5 * FMath::Abs(OutDetail.SizeM.X),
				0.5 * FMath::Abs(OutDetail.SizeM.Y),
				0.5 * FMath::Abs(OutDetail.SizeM.Z));
			OutDetail.LocalBoundsM = FBox(OutDetail.LocalCenterM - HalfM, OutDetail.LocalCenterM + HalfM);
		}

		OutDetail.bHasWorldCenter = ReadVec3(InDetailObj, TEXT("world_center"), OutDetail.WorldCenterM)
			|| ReadVec3(InDetailObj, TEXT("world_pos_m"), OutDetail.WorldCenterM)
			|| ReadVec3(InDetailObj, TEXT("world_pos"), OutDetail.WorldCenterM);
		if (!OutDetail.bHasWorldCenter)
		{
			OutDetail.WorldCenterM = InBldg.BuildingLocalToSiteM(OutDetail.LocalCenterM);
		}

		InDetailObj->TryGetNumberField(TEXT("local_yaw_deg"), OutDetail.LocalYawDeg);
		if (!InDetailObj->TryGetNumberField(TEXT("yaw_deg"), OutDetail.YawDeg))
		{
			OutDetail.YawDeg = InBldg.YawDeg + OutDetail.LocalYawDeg;
		}

		bool bExplicitEmissive = false;
		if (InDetailObj->TryGetBoolField(TEXT("emissive"), bExplicitEmissive))
		{
			OutDetail.bEmissive = bExplicitEmissive;
		}
		else
		{
			OutDetail.bEmissive = IsEmissiveArchDetailToken(OutDetail.Kind, OutDetail.MaterialKey);
		}

		return (bHasLocalCenter || bHasLocalBox || OutDetail.bHasWorldCenter);
	}

	struct FScoredBuildingCandidate
	{
		double DistSq2D = 0.0;
		int32 BuildingIndex = INDEX_NONE;
	};
}

FVector FSpaceCityBuildingInterior::BuildingLocalToSiteM(const FVector& InLocalM) const
{
	const double YawRad = FMath::DegreesToRadians(YawDeg);
	const double CosYaw = FMath::Cos(YawRad);
	const double SinYaw = FMath::Sin(YawRad);

	FVector BaseOriginM = WorldCenterM;
	if (bHasLocalOrigin)
	{
		BaseOriginM = LocalOriginM;
	}
	else if (StreetDoorway.WorldPosM.SizeSquared() > 1.0e-6)
	{
		const FVector& Lp = StreetDoorway.LocalPosM;
		const FVector& Wp = StreetDoorway.WorldPosM;
		BaseOriginM = FVector(
			Wp.X - (Lp.X * CosYaw - Lp.Y * SinYaw),
			Wp.Y - (Lp.X * SinYaw + Lp.Y * CosYaw),
			Wp.Z - Lp.Z);
	}

	return FVector(
		BaseOriginM.X + InLocalM.X * CosYaw - InLocalM.Y * SinYaw,
		BaseOriginM.Y + InLocalM.X * SinYaw + InLocalM.Y * CosYaw,
		BaseOriginM.Z + InLocalM.Z);
}

void FSpaceCityInteriorManifest::Reset()
{
	CityId.Reset();
	CityName.Reset();
	CityTitle.Reset();
	PlanetTheme.Reset();
	TotalShells = 0;
	TotalUnits = 0;
	FullShellCount = 0;
	ElevatorCount = 0;
	SkybridgeLinkedCount = 0;
	TotalInteriorWalls = 0;
	TotalInteriorDoors = 0;
	TotalFurnitureProps = 0;
	TotalArchDetails = 0;
	ProtrusionCount = 0;
	RoomOverlapCount = 0;
	MaxProtrusionM = 0.0;
	MaxFlushDoorwayErrM = 0.0;
	BfsWalkabilityPct = 0.0;
	bValidationPassed = false;
	Buildings.Reset();
	CanonicalElevators.Reset();
	GridCells.Reset();
	DoorwayGridCells.Reset();
	BuildingIdToIndex.Reset();
}

FIntPoint FSpaceCityInteriorManifest::ToGridCell(const FVector& InPosM)
{
	return FIntPoint(
		FMath::FloorToInt32(InPosM.X / SpatialGridCellSizeM),
		FMath::FloorToInt32(InPosM.Y / SpatialGridCellSizeM));
}

FString FSpaceCityInteriorManifest::ResolveSidecarPath(const FString& InCitySlug)
{
	const FString Trimmed = InCitySlug.TrimStartAndEnd();
	if (Trimmed.IsEmpty())
	{
		return FString();
	}

	if (FPaths::FileExists(Trimmed))
	{
		return Trimmed;
	}

	const FString Lower = Trimmed.ToLower();
	FString CanonicalSlug = Lower;
	FString CitySubdir;

	// Only bind V2 city interior sidecars to explicit modular V2 city slugs so legacy monolithic
	// sites (e.g. the 226 m legacy "meridian" disc) never load a 9 km V2 interior manifest.
	if (Lower == TEXT("meridian_v2") || Lower == TEXT("port_meridian") || Lower == TEXT("meridian_v10") || Lower == TEXT("meridian_v11"))
	{
		CanonicalSlug = TEXT("meridian_v11");
	}
	else if (Lower == TEXT("mos_karran_v2") || Lower == TEXT("mos_karran_v3") || Lower == TEXT("mos_karran_v4"))
	{
		CanonicalSlug = TEXT("mos_karran_v4");
	}
	else if (Lower == TEXT("frostveil") || Lower == TEXT("frostveil_v1") || Lower == TEXT("vesper_frostveil") || Lower == TEXT("vesper_frostveil_v1"))
	{
		CanonicalSlug = TEXT("frostveil_v1");
		CitySubdir = TEXT("vesper_frostveil");
	}
	else if (Lower == TEXT("obsidian") || Lower == TEXT("obsidian_v1") || Lower == TEXT("cinder_obsidian") || Lower == TEXT("cinder_obsidian_v1"))
	{
		CanonicalSlug = TEXT("obsidian_v1");
		CitySubdir = TEXT("cinder_obsidian");
	}

	const FString ContentPlacesDir = FPaths::ProjectContentDir() / TEXT("Places");
	const FString GeneratedDir = FPaths::ProjectDir() / TEXT("SourceAssets") / TEXT("generated");

	TArray<FString> Candidates;
	auto AddSlugCandidates = [&Candidates, &ContentPlacesDir, &GeneratedDir, &CitySubdir](const FString& Slug)
	{
		const FString FileNameV2 = Slug + TEXT("_interior_manifest_v2.json");
		const FString FileName = Slug + TEXT("_interior_manifest.json");
		Candidates.AddUnique(ContentPlacesDir / TEXT("CityInteriors") / FileNameV2);
		Candidates.AddUnique(GeneratedDir / TEXT("city_interiors_v2") / FileNameV2);
		Candidates.AddUnique(ContentPlacesDir / FileName);
		Candidates.AddUnique(ContentPlacesDir / TEXT("CityInteriors") / FileName);
		if (!CitySubdir.IsEmpty())
		{
			Candidates.AddUnique(ContentPlacesDir / CitySubdir / FileName);
		}
		Candidates.AddUnique(GeneratedDir / TEXT("city_interiors_v2") / FileName);
		Candidates.AddUnique(GeneratedDir / TEXT("city_interiors_v1") / FileName);
		if (!CitySubdir.IsEmpty())
		{
			Candidates.AddUnique(GeneratedDir / TEXT("cities") / CitySubdir / FileName);
		}
		Candidates.AddUnique(GeneratedDir / TEXT("cities") / Slug / FileName);
	};

	// The Medina survey uses the original Mos Karran V4 site. Older packs
	// have only the analytical manifest, which remains a valid fallback.
	if (Lower == TEXT("mos_karran_v2") && !FParse::Param(FCommandLine::Get(), TEXT("MosLegacyInteriors"))
		&& FPaths::FileExists(ContentPlacesDir / TEXT("CityInteriors/mos_karran_medina_v1_approaches.json")))
	{
		Candidates.Add(ContentPlacesDir / TEXT("CityInteriors/mos_karran_medina_v1_interior_manifest_v2.json"));
	}
	AddSlugCandidates(CanonicalSlug);
	if (CanonicalSlug == TEXT("meridian_v11"))
	{
		AddSlugCandidates(TEXT("meridian_v10"));
	}
	else if (CanonicalSlug == TEXT("mos_karran_v4"))
	{
		AddSlugCandidates(TEXT("mos_karran_v3"));
	}
	if (Lower != CanonicalSlug)
	{
		AddSlugCandidates(Lower);
	}

	for (const FString& CandidatePath : Candidates)
	{
		if (FPaths::FileExists(CandidatePath))
		{
			return CandidatePath;
		}
	}

	return FString();
}

bool FSpaceCityInteriorManifest::LoadFromFile(const FString& InFilePath, FString* OutError,
	const TArray<TSharedPtr<FJsonValue>>* FittedTowers)
{
	Reset();

	if (InFilePath.IsEmpty() || !FPaths::FileExists(InFilePath))
	{
		if (OutError)
		{
			*OutError = FString::Printf(TEXT("City interior sidecar manifest not found: %s"), *InFilePath);
		}
		return false;
	}

	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *InFilePath))
	{
		if (OutError)
		{
			*OutError = FString::Printf(TEXT("Failed to read city interior sidecar manifest: %s"), *InFilePath);
		}
		return false;
	}

	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		if (OutError)
		{
			*OutError = FString::Printf(TEXT("Failed to deserialize JSON in city interior manifest: %s"), *InFilePath);
		}
		return false;
	}

	if (FittedTowers && InFilePath.EndsWith(TEXT("mos_karran_medina_v1_interior_manifest_v2.json")))
	{
		// Replace the matching entries in place. Do not reorder the
		// building or lift arrays used for residents, saves and terminals.
		using FArray = TArray<TSharedPtr<FJsonValue>>;
		const FArray *Units = nullptr, *Cabs = nullptr;
		if (!RootObj->TryGetArrayField(TEXT("full_shells"), Units)
			|| !RootObj->TryGetArrayField(TEXT("elevators"), Cabs))
		{
			if (OutError) { *OutError = TEXT("Incomplete Medina elevator manifest"); }
			return false;
		}
		auto IndexRows = [](const FArray& Rows, const TCHAR* Key)
		{
			TMap<FString,int32> Result;
			for (int32 I = 0; I < Rows.Num(); ++I)
			{
				const TSharedPtr<FJsonObject>* Obj = nullptr;
				FString Value;
				if (Rows[I] && Rows[I]->TryGetObject(Obj) && (*Obj)->TryGetStringField(Key, Value))
				{
					Result.Add(Value, I);
				}
			}
			return Result;
		};
		const auto UnitIndex = IndexRows(*Units, TEXT("unit_id"));
		const auto CabIndex = IndexRows(*Cabs, TEXT("shaft_id"));
		FArray Full = *Units, Lifts = *Cabs;
		for (const auto& Entry : *FittedTowers)
		{
			const TSharedPtr<FJsonObject> Unit = Entry->AsObject();
			const FArray* Updated = nullptr;
			const TSharedPtr<FJsonObject>* Cab = nullptr;
			FString Address, Shaft;
			if (!Unit || !Unit->TryGetStringField(TEXT("unit_id"), Address)
				|| !Unit->TryGetArrayField(TEXT("elevators"), Updated) || Updated->Num() != 1
				|| !(*Updated)[0]->TryGetObject(Cab) || !(*Cab)->TryGetStringField(TEXT("shaft_id"), Shaft)
				|| Shaft != Address + TEXT("_elev_0") || !UnitIndex.Contains(Address) || !CabIndex.Contains(Shaft))
			{
				if (OutError) { *OutError = TEXT("Stale Medina lift address ") + Address; }
				return false;
			}
			Full[UnitIndex.FindChecked(Address)] = Entry;
			Lifts[CabIndex.FindChecked(Shaft)] = (*Updated)[0];
		}
		RootObj->SetArrayField(TEXT("full_shells"), MoveTemp(Full));
		RootObj->SetArrayField(TEXT("elevators"), MoveTemp(Lifts));
	}
	return LoadFromJsonObject(RootObj, OutError);
}

bool FSpaceCityInteriorManifest::LoadFromJsonObject(const TSharedPtr<FJsonObject>& InRoot, FString* OutError)
{
	Reset();

	if (!InRoot.IsValid())
	{
		if (OutError)
		{
			*OutError = TEXT("Null JSON root object passed to FSpaceCityInteriorManifest::LoadFromJsonObject");
		}
		return false;
	}

	// 1. Parse summary & validation diagnostics.
	const TSharedPtr<FJsonObject>* SummaryObjPtr = nullptr;
	if (InRoot->TryGetObjectField(TEXT("summary"), SummaryObjPtr) && SummaryObjPtr && SummaryObjPtr->IsValid())
	{
		const TSharedPtr<FJsonObject>& SummaryObj = *SummaryObjPtr;
		SummaryObj->TryGetStringField(TEXT("city_name"), CityName);
		SummaryObj->TryGetStringField(TEXT("city_title"), CityTitle);
		SummaryObj->TryGetStringField(TEXT("city_version"), CityId);
		if (CityId.IsEmpty())
		{
			CityId = CityName;
		}
		SummaryObj->TryGetStringField(TEXT("planet_theme"), PlanetTheme);

		if (!ReadInt32Field(SummaryObj, TEXT("exterior_shells_detected"), TotalShells))
		{
			ReadInt32Field(SummaryObj, TEXT("exterior_shells_matched"), TotalShells);
		}
		ReadInt32Field(SummaryObj, TEXT("matched_building_units"), TotalUnits);
		ReadInt32Field(SummaryObj, TEXT("tier2_full_shells_count"), FullShellCount);
		ReadInt32Field(SummaryObj, TEXT("canonical_elevators_emitted"), ElevatorCount);
		ReadInt32Field(SummaryObj, TEXT("skybridge_linked_buildings"), SkybridgeLinkedCount);

		const TSharedPtr<FJsonObject>* ValidationObjPtr = nullptr;
		if (SummaryObj->TryGetObjectField(TEXT("validation"), ValidationObjPtr)
			&& ValidationObjPtr
			&& ValidationObjPtr->IsValid())
		{
			const TSharedPtr<FJsonObject>& ValidationObj = *ValidationObjPtr;
			ValidationObj->TryGetBoolField(TEXT("passed"), bValidationPassed);
			ReadInt32Field(ValidationObj, TEXT("protrusion_count"), ProtrusionCount);
			ReadInt32Field(ValidationObj, TEXT("room_overlap_count"), RoomOverlapCount);
			ValidationObj->TryGetNumberField(TEXT("max_protrusion_m"), MaxProtrusionM);
			ValidationObj->TryGetNumberField(TEXT("max_flush_doorway_err_m"), MaxFlushDoorwayErrM);
			ValidationObj->TryGetNumberField(TEXT("bfs_walkability_pct"), BfsWalkabilityPct);
		}
	}

	// 2. Parse top-level canonical elevators[].
	const TArray<TSharedPtr<FJsonValue>>* TopElevsPtr = nullptr;
	if (InRoot->TryGetArrayField(TEXT("elevators"), TopElevsPtr) && TopElevsPtr)
	{
		CanonicalElevators.Reserve(TopElevsPtr->Num());
		for (int32 ElevIdx = 0; ElevIdx < TopElevsPtr->Num(); ++ElevIdx)
		{
			const TSharedPtr<FJsonObject> ElevObj =
				(*TopElevsPtr)[ElevIdx].IsValid() ? (*TopElevsPtr)[ElevIdx]->AsObject() : nullptr;
			FSpaceCityInteriorElevatorRef ParsedElev;
			if (ParseElevatorRef(ElevObj, ParsedElev))
			{
				CanonicalElevators.Add(MoveTemp(ParsedElev));
			}
		}
	}

	// 3. Parse Tier-1 interior_seed_manifest[] (all matched building units across the city).
	const TArray<TSharedPtr<FJsonValue>>* SeedArrPtr = nullptr;
	if (InRoot->TryGetArrayField(TEXT("interior_seed_manifest"), SeedArrPtr) && SeedArrPtr)
	{
		Buildings.Reserve(SeedArrPtr->Num());
		BuildingIdToIndex.Reserve(SeedArrPtr->Num());

		for (int32 SeedIdx = 0; SeedIdx < SeedArrPtr->Num(); ++SeedIdx)
		{
			const TSharedPtr<FJsonObject> SeedObj =
				(*SeedArrPtr)[SeedIdx].IsValid() ? (*SeedArrPtr)[SeedIdx]->AsObject() : nullptr;
			if (!SeedObj.IsValid())
			{
				continue;
			}

			FSpaceCityBuildingInterior Bldg;
			SeedObj->TryGetStringField(TEXT("unit_id"), Bldg.BuildingId);
			if (Bldg.BuildingId.IsEmpty())
			{
				continue;
			}
			SeedObj->TryGetStringField(TEXT("shell_id"), Bldg.ShellId);
			SeedObj->TryGetStringField(TEXT("parent_part_id"), Bldg.ShellPartId);
			SeedObj->TryGetStringField(TEXT("district"), Bldg.District);
			SeedObj->TryGetStringField(TEXT("neighborhood"), Bldg.Neighborhood);
			SeedObj->TryGetStringField(TEXT("archetype"), Bldg.Archetype);
			Bldg.PlanetTheme = PlanetTheme;
			SeedObj->TryGetStringField(TEXT("theme"), Bldg.Theme);
			SeedObj->TryGetStringField(TEXT("material_palette"), Bldg.MaterialPalette);

			SeedObj->TryGetNumberField(TEXT("yaw_deg"), Bldg.YawDeg);
			SeedObj->TryGetNumberField(TEXT("wealth"), Bldg.Wealth);
			SeedObj->TryGetNumberField(TEXT("seediness"), Bldg.Seediness);
			ReadInt32Field(SeedObj, TEXT("floor_count"), Bldg.FloorCount);
			SeedObj->TryGetBoolField(TEXT("skybridge_linked"), Bldg.bSkybridgeLinked);
			SeedObj->TryGetBoolField(TEXT("has_cellar"), Bldg.bHasCellar);
			SeedObj->TryGetBoolField(TEXT("has_elevator"), Bldg.bHasElevator);
			SeedObj->TryGetStringField(TEXT("elevator_style"), Bldg.ElevatorStyle);
			SeedObj->TryGetStringField(TEXT("elevator_cab_ue_static_mesh"), Bldg.ElevatorCabMeshPath);

			double SeedNum = 0.0;
			if (SeedObj->TryGetNumberField(TEXT("streaming_seed"), SeedNum) && FMath::IsFinite(SeedNum) && SeedNum >= 0.0)
			{
				Bldg.StreamingSeed = static_cast<uint32>(SeedNum);
			}

			ReadVec3(SeedObj, TEXT("footprint_m"), Bldg.FootprintM);
			ReadVec3(SeedObj, TEXT("flush_door_world_pos"), Bldg.StreetDoorway.WorldPosM);

			FVector DoorNormal = FVector::ForwardVector;
			if (ReadVec3(SeedObj, TEXT("flush_door_world_normal"), DoorNormal) && DoorNormal.SizeSquared() > 1.0e-8)
			{
				Bldg.StreetDoorway.OutwardNormal = DoorNormal.GetSafeNormal();
			}
			SeedObj->TryGetNumberField(TEXT("flush_err_m"), Bldg.StreetDoorway.FlushErrorM);
			Bldg.StreetDoorway.LocalPosM = FVector(0.0, -0.5 * Bldg.FootprintM.Y, 0.0);

			FString RoomTopology;
			if (SeedObj->TryGetStringField(TEXT("room_topology"), RoomTopology))
			{
				Bldg.StreetDoorway.PortalKind = ExtractPortalKind(RoomTopology);
			}
			if (Bldg.StreetDoorway.PortalKind.IsEmpty())
			{
				Bldg.StreetDoorway.PortalKind = TEXT("street_facade_entry");
			}

			double BaseZM = Bldg.StreetDoorway.WorldPosM.Z;
			SeedObj->TryGetNumberField(TEXT("base_z"), BaseZM);
			Bldg.WorldCenterM = ComputeSeedWorldCenter(
				Bldg.StreetDoorway.WorldPosM,
				Bldg.StreetDoorway.OutwardNormal,
				Bldg.FootprintM,
				BaseZM);
			Bldg.LocalOriginM = Bldg.WorldCenterM;
			Bldg.bHasLocalOrigin = false;
			Bldg.bFullShell = false;

			const int32 NewIdx = Buildings.Add(MoveTemp(Bldg));
			BuildingIdToIndex.Add(Buildings[NewIdx].BuildingId, NewIdx);
		}
	}

	// 4. Overlay Tier-2 full_shells[] (detailed rooms, exact flush street doorways, and canonical building elevators).
	const TArray<TSharedPtr<FJsonValue>>* FullShellsPtr = nullptr;
	if (InRoot->TryGetArrayField(TEXT("full_shells"), FullShellsPtr) && FullShellsPtr)
	{
		for (int32 ShellIdx = 0; ShellIdx < FullShellsPtr->Num(); ++ShellIdx)
		{
			const TSharedPtr<FJsonObject> ShellObj =
				(*FullShellsPtr)[ShellIdx].IsValid() ? (*FullShellsPtr)[ShellIdx]->AsObject() : nullptr;
			if (!ShellObj.IsValid())
			{
				continue;
			}

			FString UnitId;
			if (!ShellObj->TryGetStringField(TEXT("unit_id"), UnitId) || UnitId.IsEmpty())
			{
				continue;
			}

			int32 TargetIdx = INDEX_NONE;
			if (const int32* FoundIdx = BuildingIdToIndex.Find(UnitId))
			{
				TargetIdx = *FoundIdx;
			}
			else
			{
				FSpaceCityBuildingInterior NewBldg;
				NewBldg.BuildingId = UnitId;
				NewBldg.PlanetTheme = PlanetTheme;
				TargetIdx = Buildings.Add(MoveTemp(NewBldg));
				BuildingIdToIndex.Add(UnitId, TargetIdx);
			}

			FSpaceCityBuildingInterior& Bldg = Buildings[TargetIdx];
			Bldg.bFullShell = true;

			FString ShellVal;
			if (ShellObj->TryGetStringField(TEXT("parent_shell_id"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.ShellId = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("parent_part_id"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.ShellPartId = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("district"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.District = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("neighborhood_name"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.Neighborhood = ShellVal;
			}
			else if (ShellObj->TryGetStringField(TEXT("neighborhood"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.Neighborhood = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("archetype"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.Archetype = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("planet_theme"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.PlanetTheme = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("theme"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.Theme = ShellVal;
			}
			if (ShellObj->TryGetStringField(TEXT("material_palette"), ShellVal) && !ShellVal.IsEmpty())
			{
				Bldg.MaterialPalette = ShellVal;
			}

			ShellObj->TryGetNumberField(TEXT("yaw_deg"), Bldg.YawDeg);
			ShellObj->TryGetNumberField(TEXT("wealth"), Bldg.Wealth);
			ShellObj->TryGetNumberField(TEXT("seediness"), Bldg.Seediness);
			ReadInt32Field(ShellObj, TEXT("floor_count"), Bldg.FloorCount);
			ShellObj->TryGetBoolField(TEXT("has_cellar"), Bldg.bHasCellar);
			ShellObj->TryGetBoolField(TEXT("has_elevator"), Bldg.bHasElevator);
			ReadVec3(ShellObj, TEXT("footprint_m"), Bldg.FootprintM);

			const TSharedPtr<FJsonObject>* SkybridgeObjPtr = nullptr;
			if (ShellObj->TryGetObjectField(TEXT("skybridge_link"), SkybridgeObjPtr)
				&& SkybridgeObjPtr
				&& SkybridgeObjPtr->IsValid())
			{
				Bldg.bSkybridgeLinked = true;
			}

			// Compute exact ground-level LocalOriginM (building local frame origin) and WorldCenterM (footprint center).
			FVector OriginM = FVector::ZeroVector;
			if (ReadVec3(ShellObj, TEXT("origin"), OriginM))
			{
				Bldg.LocalOriginM = OriginM;
				Bldg.bHasLocalOrigin = true;

				FBox LocalContainment(ForceInit);
				if (ReadBox6(ShellObj, TEXT("containment_box_local"), LocalContainment) && LocalContainment.IsValid)
				{
					const double LocalCenterX = 0.5 * (LocalContainment.Min.X + LocalContainment.Max.X);
					const double LocalCenterY = 0.5 * (LocalContainment.Min.Y + LocalContainment.Max.Y);
					const double YawRad = FMath::DegreesToRadians(Bldg.YawDeg);
					const double CosYaw = FMath::Cos(YawRad);
					const double SinYaw = FMath::Sin(YawRad);
					Bldg.WorldCenterM = FVector(
						OriginM.X + LocalCenterX * CosYaw - LocalCenterY * SinYaw,
						OriginM.Y + LocalCenterX * SinYaw + LocalCenterY * CosYaw,
						OriginM.Z);
				}
				else
				{
					Bldg.WorldCenterM = OriginM;
				}
			}

			// Parse exact flush_street_doorway object.
			const TSharedPtr<FJsonObject>* DoorObjPtr = nullptr;
			if (ShellObj->TryGetObjectField(TEXT("flush_street_doorway"), DoorObjPtr)
				&& DoorObjPtr
				&& DoorObjPtr->IsValid())
			{
				const TSharedPtr<FJsonObject>& DoorObj = *DoorObjPtr;
				ReadVec3(DoorObj, TEXT("local_pos"), Bldg.StreetDoorway.LocalPosM);
				ReadVec3(DoorObj, TEXT("world_pos"), Bldg.StreetDoorway.WorldPosM);
				FVector FullDoorNormal = FVector::ForwardVector;
				if (ReadVec3(DoorObj, TEXT("world_normal"), FullDoorNormal) && FullDoorNormal.SizeSquared() > 1.0e-8)
				{
					Bldg.StreetDoorway.OutwardNormal = FullDoorNormal.GetSafeNormal();
				}
				DoorObj->TryGetNumberField(TEXT("flush_err_m"), Bldg.StreetDoorway.FlushErrorM);

				// Exact StreetDoorway fallback when a manifest omits explicit "origin".
				if (!Bldg.bHasLocalOrigin && Bldg.StreetDoorway.WorldPosM.SizeSquared() > 1.0e-6)
				{
					const double FallbackYawRad = FMath::DegreesToRadians(Bldg.YawDeg);
					const double FallbackCosY = FMath::Cos(FallbackYawRad);
					const double FallbackSinY = FMath::Sin(FallbackYawRad);
					const FVector& DoorLp = Bldg.StreetDoorway.LocalPosM;
					const FVector& DoorWp = Bldg.StreetDoorway.WorldPosM;
					Bldg.LocalOriginM = FVector(
						DoorWp.X - (DoorLp.X * FallbackCosY - DoorLp.Y * FallbackSinY),
						DoorWp.Y - (DoorLp.X * FallbackSinY + DoorLp.Y * FallbackCosY),
						DoorWp.Z - DoorLp.Z);
					Bldg.bHasLocalOrigin = true;
				}
			}

			FString ShellTopology;
			if (ShellObj->TryGetStringField(TEXT("room_topology"), ShellTopology))
			{
				const FString ExtractedKind = ExtractPortalKind(ShellTopology);
				if (!ExtractedKind.IsEmpty())
				{
					Bldg.StreetDoorway.PortalKind = ExtractedKind;
				}
			}
			if (Bldg.StreetDoorway.PortalKind.IsEmpty())
			{
				Bldg.StreetDoorway.PortalKind = TEXT("street_facade_entry");
			}

			// Parse Tier-2 interior rooms[].
			Bldg.Rooms.Reset();
			const TArray<TSharedPtr<FJsonValue>>* RoomsArrPtr = nullptr;
			if (ShellObj->TryGetArrayField(TEXT("rooms"), RoomsArrPtr) && RoomsArrPtr)
			{
				Bldg.Rooms.Reserve(RoomsArrPtr->Num());
				for (int32 RoomIdx = 0; RoomIdx < RoomsArrPtr->Num(); ++RoomIdx)
				{
					const TSharedPtr<FJsonObject> RoomObj =
						(*RoomsArrPtr)[RoomIdx].IsValid() ? (*RoomsArrPtr)[RoomIdx]->AsObject() : nullptr;
					FSpaceCityInteriorRoom ParsedRoom;
					if (ParseRoom(RoomObj, ParsedRoom))
					{
						Bldg.Rooms.Add(MoveTemp(ParsedRoom));
					}
				}
			}

			// Parse Track Q2 multi-room architectural partition walls[], framed doors[], and CSP-placed furniture props[].
			Bldg.InteriorWalls.Reset();
			const TArray<TSharedPtr<FJsonValue>>* WallsArrPtr = nullptr;
			if (ShellObj->TryGetArrayField(TEXT("interior_walls"), WallsArrPtr) && WallsArrPtr)
			{
				Bldg.InteriorWalls.Reserve(WallsArrPtr->Num());
				for (int32 WallIdx = 0; WallIdx < WallsArrPtr->Num(); ++WallIdx)
				{
					const TSharedPtr<FJsonObject> WallObj =
						(*WallsArrPtr)[WallIdx].IsValid() ? (*WallsArrPtr)[WallIdx]->AsObject() : nullptr;
					FSpaceCityInteriorWall ParsedWall;
					if (ParseInteriorWall(WallObj, ParsedWall))
					{
						Bldg.InteriorWalls.Add(MoveTemp(ParsedWall));
					}
				}
				TotalInteriorWalls += Bldg.InteriorWalls.Num();
			}

			Bldg.InteriorDoors.Reset();
			const TArray<TSharedPtr<FJsonValue>>* DoorsArrPtr = nullptr;
			if (ShellObj->TryGetArrayField(TEXT("interior_doors"), DoorsArrPtr) && DoorsArrPtr)
			{
				Bldg.InteriorDoors.Reserve(DoorsArrPtr->Num());
				for (int32 DoorIdx = 0; DoorIdx < DoorsArrPtr->Num(); ++DoorIdx)
				{
					const TSharedPtr<FJsonObject> DoorObj =
						(*DoorsArrPtr)[DoorIdx].IsValid() ? (*DoorsArrPtr)[DoorIdx]->AsObject() : nullptr;
					FSpaceCityInteriorDoor ParsedDoor;
					if (ParseInteriorDoor(DoorObj, ParsedDoor))
					{
						Bldg.InteriorDoors.Add(MoveTemp(ParsedDoor));
					}
				}
				TotalInteriorDoors += Bldg.InteriorDoors.Num();
			}

			Bldg.Props.Reset();
			const TArray<TSharedPtr<FJsonValue>>* PropsArrPtr = nullptr;
			if (ShellObj->TryGetArrayField(TEXT("props"), PropsArrPtr) && PropsArrPtr)
			{
				Bldg.Props.Reserve(PropsArrPtr->Num());
				for (int32 PropIdx = 0; PropIdx < PropsArrPtr->Num(); ++PropIdx)
				{
					const TSharedPtr<FJsonObject> PropObj =
						(*PropsArrPtr)[PropIdx].IsValid() ? (*PropsArrPtr)[PropIdx]->AsObject() : nullptr;
					FSpaceCityInteriorProp ParsedProp;
					if (ParseInteriorProp(PropObj, ParsedProp))
					{
						Bldg.Props.Add(MoveTemp(ParsedProp));
					}
				}
				TotalFurnitureProps += Bldg.Props.Num();
			}

			// Parse architectural finish / structural_details[] (with arch_details[] fallback alias).
			Bldg.ArchDetails.Reset();
			const TArray<TSharedPtr<FJsonValue>>* ArchDetailsArrPtr = nullptr;
			if ((!ShellObj->TryGetArrayField(TEXT("structural_details"), ArchDetailsArrPtr) || !ArchDetailsArrPtr || ArchDetailsArrPtr->IsEmpty())
				&& ShellObj->TryGetArrayField(TEXT("arch_details"), ArchDetailsArrPtr))
			{
				// Fallback alias populated ArchDetailsArrPtr.
			}
			if (ArchDetailsArrPtr && !ArchDetailsArrPtr->IsEmpty())
			{
				Bldg.ArchDetails.Reserve(ArchDetailsArrPtr->Num());
				for (int32 DetailIdx = 0; DetailIdx < ArchDetailsArrPtr->Num(); ++DetailIdx)
				{
					const TSharedPtr<FJsonObject> DetailObj =
						(*ArchDetailsArrPtr)[DetailIdx].IsValid() ? (*ArchDetailsArrPtr)[DetailIdx]->AsObject() : nullptr;
					FSpaceCityInteriorArchDetail ParsedDetail;
					if (ParseArchDetail(DetailObj, Bldg, ParsedDetail))
					{
						if (ParsedDetail.DetailId.IsEmpty())
						{
							ParsedDetail.DetailId = FString::Printf(TEXT("s%d"), DetailIdx);
						}
						Bldg.ArchDetails.Add(MoveTemp(ParsedDetail));
					}
				}
				TotalArchDetails += Bldg.ArchDetails.Num();
			}

			// Parse canonical building elevators[].
			Bldg.Elevators.Reset();
			const TArray<TSharedPtr<FJsonValue>>* BldgElevsPtr = nullptr;
			if (ShellObj->TryGetArrayField(TEXT("elevators"), BldgElevsPtr) && BldgElevsPtr)
			{
				Bldg.Elevators.Reserve(BldgElevsPtr->Num());
				for (int32 BldgElevIdx = 0; BldgElevIdx < BldgElevsPtr->Num(); ++BldgElevIdx)
				{
					const TSharedPtr<FJsonObject> BldgElevObj =
						(*BldgElevsPtr)[BldgElevIdx].IsValid() ? (*BldgElevsPtr)[BldgElevIdx]->AsObject() : nullptr;
					FSpaceCityInteriorElevatorRef ParsedBldgElev;
					if (ParseElevatorRef(BldgElevObj, ParsedBldgElev))
					{
						Bldg.Elevators.Add(MoveTemp(ParsedBldgElev));
					}
				}
				if (Bldg.Elevators.Num() > 0)
				{
					Bldg.bHasElevator = true;
					if (Bldg.ElevatorStyle.IsEmpty())
					{
						Bldg.ElevatorStyle = Bldg.Elevators[0].Style;
					}
					if (Bldg.ElevatorCabMeshPath.IsEmpty())
					{
						Bldg.ElevatorCabMeshPath = Bldg.Elevators[0].CabStaticMeshPath;
					}
				}
			}

			// Parse canonical building envelope{} (roof deck, rooftop pad, elevator shaft, verified doors & window bays).
			Bldg.Envelope = FSpaceCityBuildingEnvelope();
			TSharedPtr<FJsonObject> EnvelopeObj;
			if (ReadOptObject(ShellObj, TEXT("envelope"), EnvelopeObj))
			{
				ParseBuildingEnvelope(EnvelopeObj, Bldg, Bldg.Envelope);
			}
		}
	}

	if (Buildings.IsEmpty())
	{
		if (OutError)
		{
			*OutError = TEXT("City interior manifest contained 0 matched buildings.");
		}
		return false;
	}

	// Reconcile summary counts directly from parsed structures.
	int32 ParsedFullShellCount = 0;
	int32 ParsedSkybridgeCount = 0;
	for (const FSpaceCityBuildingInterior& Bldg : Buildings)
	{
		if (Bldg.bFullShell)
		{
			++ParsedFullShellCount;
		}
		if (Bldg.bSkybridgeLinked)
		{
			++ParsedSkybridgeCount;
		}
	}

	TotalUnits = Buildings.Num();
	FullShellCount = ParsedFullShellCount;
	if (TotalShells <= 0)
	{
		TotalShells = Buildings.Num();
	}
	if (CanonicalElevators.Num() > 0)
	{
		ElevatorCount = CanonicalElevators.Num();
	}
	if (SkybridgeLinkedCount <= 0)
	{
		SkybridgeLinkedCount = ParsedSkybridgeCount;
	}

	BuildSpatialGrid();
	return true;
}

void FSpaceCityInteriorManifest::BuildSpatialGrid()
{
	GridCells.Reset();
	DoorwayGridCells.Reset();
	BuildingIdToIndex.Reset();
	BuildingIdToIndex.Reserve(Buildings.Num());

	for (int32 BldgIdx = 0; BldgIdx < Buildings.Num(); ++BldgIdx)
	{
		const FSpaceCityBuildingInterior& Bldg = Buildings[BldgIdx];
		if (!Bldg.BuildingId.IsEmpty())
		{
			BuildingIdToIndex.Add(Bldg.BuildingId, BldgIdx);
		}

		const FIntPoint CenterCell = ToGridCell(Bldg.WorldCenterM);
		GridCells.FindOrAdd(CenterCell).Add(BldgIdx);

		const FIntPoint DoorCell = ToGridCell(Bldg.StreetDoorway.WorldPosM);
		DoorwayGridCells.FindOrAdd(DoorCell).Add(BldgIdx);
	}
}

void FSpaceCityInteriorManifest::QueryRadius(
	const FVector& InSitePosM,
	const double InRadiusM,
	TArray<int32>& OutBuildingIndices,
	const int32 InMaxResults) const
{
	OutBuildingIndices.Reset();
	if (InRadiusM < 0.0 || Buildings.IsEmpty() || GridCells.IsEmpty())
	{
		return;
	}

	const double RadiusSq = InRadiusM * InRadiusM;
	const int32 MinCellX = FMath::FloorToInt32((InSitePosM.X - InRadiusM) / SpatialGridCellSizeM);
	const int32 MaxCellX = FMath::FloorToInt32((InSitePosM.X + InRadiusM) / SpatialGridCellSizeM);
	const int32 MinCellY = FMath::FloorToInt32((InSitePosM.Y - InRadiusM) / SpatialGridCellSizeM);
	const int32 MaxCellY = FMath::FloorToInt32((InSitePosM.Y + InRadiusM) / SpatialGridCellSizeM);

	TArray<FScoredBuildingCandidate> Scored;
	for (int32 CellX = MinCellX; CellX <= MaxCellX; ++CellX)
	{
		for (int32 CellY = MinCellY; CellY <= MaxCellY; ++CellY)
		{
			const TArray<int32>* Bucket = GridCells.Find(FIntPoint(CellX, CellY));
			if (!Bucket)
			{
				continue;
			}
			for (const int32 BldgIdx : *Bucket)
			{
				const double DistSq2D = FVector::DistSquared2D(InSitePosM, Buildings[BldgIdx].WorldCenterM);
				if (DistSq2D <= RadiusSq)
				{
					Scored.Add(FScoredBuildingCandidate{DistSq2D, BldgIdx});
				}
			}
		}
	}

	Algo::Sort(Scored, [](const FScoredBuildingCandidate& A, const FScoredBuildingCandidate& B)
	{
		if (FMath::Abs(A.DistSq2D - B.DistSq2D) > 1.0e-9)
		{
			return A.DistSq2D < B.DistSq2D;
		}
		return A.BuildingIndex < B.BuildingIndex;
	});

	const int32 ResultCount = (InMaxResults > 0 && Scored.Num() > InMaxResults) ? InMaxResults : Scored.Num();
	OutBuildingIndices.Reserve(ResultCount);
	for (int32 OutIdx = 0; OutIdx < ResultCount; ++OutIdx)
	{
		OutBuildingIndices.Add(Scored[OutIdx].BuildingIndex);
	}
}

const FSpaceCityBuildingInterior* FSpaceCityInteriorManifest::FindNearestDoorway(
	const FVector& InSitePosM,
	const double InMaxDistM,
	double* OutDistM) const
{
	if (InMaxDistM < 0.0 || Buildings.IsEmpty() || DoorwayGridCells.IsEmpty())
	{
		return nullptr;
	}

	const double MaxDistSq = InMaxDistM * InMaxDistM;
	const int32 MinCellX = FMath::FloorToInt32((InSitePosM.X - InMaxDistM) / SpatialGridCellSizeM);
	const int32 MaxCellX = FMath::FloorToInt32((InSitePosM.X + InMaxDistM) / SpatialGridCellSizeM);
	const int32 MinCellY = FMath::FloorToInt32((InSitePosM.Y - InMaxDistM) / SpatialGridCellSizeM);
	const int32 MaxCellY = FMath::FloorToInt32((InSitePosM.Y + InMaxDistM) / SpatialGridCellSizeM);

	int32 BestIdx = INDEX_NONE;
	double BestDistSq = MaxDistSq;

	for (int32 CellX = MinCellX; CellX <= MaxCellX; ++CellX)
	{
		for (int32 CellY = MinCellY; CellY <= MaxCellY; ++CellY)
		{
			const TArray<int32>* Bucket = DoorwayGridCells.Find(FIntPoint(CellX, CellY));
			if (!Bucket)
			{
				continue;
			}
			for (const int32 BldgIdx : *Bucket)
			{
				const double DistSq = FVector::DistSquared(InSitePosM, Buildings[BldgIdx].StreetDoorway.WorldPosM);
				if (DistSq <= BestDistSq)
				{
					const bool bStrictlyCloser = (BestIdx == INDEX_NONE) || (DistSq < BestDistSq - 1.0e-9);
					const bool bTieBreakBetter = (FMath::Abs(DistSq - BestDistSq) <= 1.0e-9) && (BldgIdx < BestIdx);
					if (bStrictlyCloser || bTieBreakBetter)
					{
						BestDistSq = DistSq;
						BestIdx = BldgIdx;
					}
				}
			}
		}
	}

	if (BestIdx == INDEX_NONE)
	{
		return nullptr;
	}

	if (OutDistM)
	{
		*OutDistM = FMath::Sqrt(BestDistSq);
	}
	return &Buildings[BestIdx];
}

const FSpaceCityBuildingInterior* FSpaceCityInteriorManifest::FindBuildingById(const FString& InBuildingId) const
{
	if (const int32* FoundIdx = BuildingIdToIndex.Find(InBuildingId))
	{
		if (Buildings.IsValidIndex(*FoundIdx))
		{
			return &Buildings[*FoundIdx];
		}
	}
	return nullptr;
}

void FSpaceCityInteriorStreamer::Reset()
{
	ActiveSet.Reset();
	ActiveList.Reset();
}

FSpaceCityInteriorStreamer::FStreamDelta FSpaceCityInteriorStreamer::UpdatePlayerPosition(
	const FSpaceCityInteriorManifest& InManifest,
	const FVector& InPlayerSiteM)
{
	FStreamDelta Delta;

	const double EffectiveLoadM = FMath::Max(LoadRadiusM, 0.0);
	const double EffectiveUnloadM = FMath::Max(UnloadRadiusM, EffectiveLoadM);
	const double HysteresisMarginM = EffectiveUnloadM - EffectiveLoadM;
	const double EffectiveUnloadSq = EffectiveUnloadM * EffectiveUnloadM;
	const int32 EffectiveMaxActive = FMath::Max(MaxActiveBuildings, 0);

	// 1. Unload any active buildings that are invalid or beyond the outer hysteresis boundary (UnloadRadiusM).
	for (const int32 ActiveIdx : ActiveList)
	{
		const bool bInvalid = !InManifest.Buildings.IsValidIndex(ActiveIdx);
		const bool bOutOfRange = bInvalid
			|| (FVector::DistSquared2D(InPlayerSiteM, InManifest.Buildings[ActiveIdx].WorldCenterM) > EffectiveUnloadSq);
		if (bOutOfRange)
		{
			ActiveSet.Remove(ActiveIdx);
			Delta.UnloadIndices.Add(ActiveIdx);
		}
	}

	// 2. If MaxActiveBuildings was lowered below current ActiveSet size, evict farthest active buildings first.
	if (ActiveSet.Num() > EffectiveMaxActive)
	{
		TArray<FScoredBuildingCandidate> Remaining;
		Remaining.Reserve(ActiveSet.Num());
		for (const int32 ActiveIdx : ActiveSet)
		{
			const double DistSq2D = FVector::DistSquared2D(InPlayerSiteM, InManifest.Buildings[ActiveIdx].WorldCenterM);
			Remaining.Add(FScoredBuildingCandidate{DistSq2D, ActiveIdx});
		}
		Algo::Sort(Remaining, [](const FScoredBuildingCandidate& A, const FScoredBuildingCandidate& B)
		{
			if (FMath::Abs(A.DistSq2D - B.DistSq2D) > 1.0e-9)
			{
				return A.DistSq2D > B.DistSq2D;
			}
			return A.BuildingIndex > B.BuildingIndex;
		});

		const int32 ExcessCount = ActiveSet.Num() - EffectiveMaxActive;
		for (int32 EvictIdx = 0; EvictIdx < ExcessCount; ++EvictIdx)
		{
			const int32 BldgIdx = Remaining[EvictIdx].BuildingIndex;
			ActiveSet.Remove(BldgIdx);
			Delta.UnloadIndices.Add(BldgIdx);
		}
	}

	// 3. Query candidates inside inner LoadRadiusM (already sorted nearest-first).
	if (EffectiveMaxActive > 0)
	{
		TArray<int32> Candidates;
		InManifest.QueryRadius(InPlayerSiteM, EffectiveLoadM, Candidates, 0);

		for (const int32 CandIdx : Candidates)
		{
			if (ActiveSet.Contains(CandIdx))
			{
				continue;
			}

			if (ActiveSet.Num() < EffectiveMaxActive)
			{
				ActiveSet.Add(CandIdx);
				Delta.LoadIndices.Add(CandIdx);
				continue;
			}

			// Budget is full: only swap out the farthest active building when the new candidate
			// is closer by strictly more than the hysteresis band (UnloadRadiusM - LoadRadiusM),
			// guaranteeing zero oscillation/thrashing inside dense urban blocks.
			const double CandDistM = FVector::Dist2D(InPlayerSiteM, InManifest.Buildings[CandIdx].WorldCenterM);
			int32 FarthestIdx = INDEX_NONE;
			double FarthestDistM = -1.0;

			for (const int32 ActiveIdx : ActiveSet)
			{
				const double ActiveDistM = FVector::Dist2D(InPlayerSiteM, InManifest.Buildings[ActiveIdx].WorldCenterM);
				if (FarthestIdx == INDEX_NONE
					|| ActiveDistM > FarthestDistM + 1.0e-9
					|| (FMath::Abs(ActiveDistM - FarthestDistM) <= 1.0e-9 && ActiveIdx > FarthestIdx))
				{
					FarthestDistM = ActiveDistM;
					FarthestIdx = ActiveIdx;
				}
			}

			if (FarthestIdx != INDEX_NONE && FarthestDistM > CandDistM + HysteresisMarginM + 1.0e-6)
			{
				ActiveSet.Remove(FarthestIdx);
				Delta.UnloadIndices.Add(FarthestIdx);
				ActiveSet.Add(CandIdx);
				Delta.LoadIndices.Add(CandIdx);
			}
			else
			{
				// Candidates are sorted nearest-first; no farther candidate can satisfy the hysteresis swap condition.
				break;
			}
		}
	}

	// 4. Sync sorted ActiveList with ActiveSet for deterministic O(1)-ref access via ActiveIndices().
	ActiveList.Reset(ActiveSet.Num());
	for (const int32 ActiveIdx : ActiveSet)
	{
		ActiveList.Add(ActiveIdx);
	}
	Algo::Sort(ActiveList);

	return Delta;
}
