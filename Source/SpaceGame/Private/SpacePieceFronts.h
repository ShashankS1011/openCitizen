#pragma once

#include "CoreMinimal.h"
#include "SpaceSmartObjectRegistry.h"

/**
 * Which side of a piece of furniture is its front. The first registry was written without looking at the models: at six of them sellers
 * stood among the stools and customers at the back panel. The registry comes with a package and the code with every build, so either may
 * be the older one: each place is known by where it was, and put right once.
 */
namespace SpacePieceFronts
{
	struct FMoved { const TCHAR* Part; const TCHAR* Slot; double WasY; FVector Entry; double Faces; FVector Hand; }; // faces 0: no such place
	static const FMoved Moved[] = {
		{TEXT("mkf_street_kiosk_counter_4m"), TEXT("vendor_post"), -1.684, {0., 1.153, 0.}, -1., {0., 0.573, 0.96}},
		{TEXT("mkf_street_kiosk_counter_4m"), TEXT("customer_left"), 1.15, {0.994, -1.681, 0.}, 1., {0.994, -1.101, 0.96}},
		{TEXT("mkf_street_kiosk_counter_4m"), TEXT("customer_right"), 1.15, {-0.994, -1.681, 0.}, 1., {-0.994, -1.101, 0.96}},
		{TEXT("mkl_vending_dispenser_unit"), TEXT("kiosk_front"), 1.139, {0., -1.144, 0.}, 1., {0., -0.425, 1.24}},
		{TEXT("mku_grimy_vending_kiosk_2m"), TEXT("kiosk_front"), 1.164, {0., -1.216, 0.}, 1., {0., -0.482, 1.22}},
		{TEXT("fs_market_stall_4m"), TEXT("vendor_post"), 1.08, {-0.35, -0.68, 0.}, 1., {-0.35, -0.18, 0.96}},
		{TEXT("fs_market_stall_4m"), TEXT("customer_left"), -0.72, {0.15, 1.1, 0.}, -1., {0.15, 0.58, 0.96}},
		{TEXT("fs_market_stall_4m"), TEXT("customer_right"), -0.72, {-0.95, 1.1, 0.}, -1., {-0.95, 0.58, 0.96}},
		{TEXT("sh2_bazaar_salvage_stall_4m"), TEXT("vendor_post"), 1.12, {-0.35, -0.64, 0.}, 1., {-0.35, -0.16, 0.96}},
		{TEXT("sh2_bazaar_salvage_stall_4m"), TEXT("customer_left"), -0.36, {0.8, 1.21, 0.}, -1., {0.8, 0.66, 0.96}},
		{TEXT("sh2_bazaar_salvage_stall_4m"), TEXT("customer_right"), -0.36, {-0.8, 1.21, 0.}, -1., {-0.8, 0.66, 0.96}},
		{TEXT("mku_blackmarket_stall_canopy_4m"), TEXT("customer_left"), -0.98, {-0.85, -1.34, 0.}, 1., {-0.85, -0.8, 0.96}},
		{TEXT("mku_blackmarket_stall_canopy_4m"), TEXT("customer_right"), -0.98, {0.85, -1.34, 0.}, 1., {0.85, -0.8, 0.96}},
		{TEXT("mktr_ticket_holo_kiosk_2m"), TEXT("kiosk_back"), 1.214, {0., 0., 0.}, 0., {0., 0., 0.}},
		{TEXT("mkhs_upscale_cocktail_bar_4m"), TEXT("bartender_station"), 0.35, {0., 0.18, 0.}, -1., {0., -0.14, 1.08}},
	};

	/** Tram and coach: their places lay 50 to 120 cm under the cabin floor, two of them in the joint between the cars, and the coach has no seats at all. */
	struct FAboard { const TCHAR* Part; const TCHAR* Slot; bool bThere; FVector Entry; FVector Hip; double Faces; }; // no hip: they stand
	static const FAboard Aboard[] = {
		{TEXT("mktr_street_tram_articulated_car_12m"), TEXT("transit_seat_south_0"), true, FVector(-4., -0.35, 0.86), FVector(-4., -0.97, 1.26), 1.},
		{TEXT("mktr_street_tram_articulated_car_12m"), TEXT("transit_seat_south_1"), false, FVector(0., 0., 0.), FVector(0., 0., 0.), 0.},
		{TEXT("mktr_street_tram_articulated_car_12m"), TEXT("transit_seat_south_2"), true, FVector(4., -0.35, 0.86), FVector(4., -0.97, 1.26), 1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_south_0"), true, FVector(-4.098, -0.42, 1.56), FVector(0., 0., 0.), 1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_south_1"), true, FVector(-1.666, -0.8, 1.56), FVector(0., 0., 0.), -1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_south_2"), true, FVector(1.366, -0.42, 1.56), FVector(0., 0., 0.), 1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_south_3"), true, FVector(3.798, -0.8, 1.56), FVector(0., 0., 0.), -1.},
		{TEXT("mktr_street_tram_articulated_car_12m"), TEXT("transit_seat_north_0"), true, FVector(-4., 0.35, 0.86), FVector(-4., 0.97, 1.26), -1.},
		{TEXT("mktr_street_tram_articulated_car_12m"), TEXT("transit_seat_north_1"), false, FVector(0., 0., 0.), FVector(0., 0., 0.), 0.},
		{TEXT("mktr_street_tram_articulated_car_12m"), TEXT("transit_seat_north_2"), true, FVector(4., 0.35, 0.86), FVector(4., 0.97, 1.26), -1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_north_0"), true, FVector(-4.098, 0.42, 1.56), FVector(0., 0., 0.), -1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_north_1"), true, FVector(-1.066, 0.8, 1.56), FVector(0., 0., 0.), 1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_north_2"), true, FVector(1.366, 0.42, 1.56), FVector(0., 0., 0.), -1.},
		{TEXT("mktr_maglev_passenger_coach_14m"), TEXT("transit_seat_north_3"), true, FVector(4.398, 0.8, 1.56), FVector(0., 0., 0.), 1.},
	};

	inline void Settle(FSpacePropInteractionDef& Def)
	{
		for (const FAboard& Each : Aboard)
		{
			if (Def.PartId != Each.Part) { continue; }
			const int32 At = Def.Slots.IndexOfByPredicate([&](const FSpaceSmartObjectSlotDef& Slot) { return Slot.SlotName == Each.Slot; });
			if (At == INDEX_NONE) { continue; }
			if (!Each.bThere) { Def.Slots.RemoveAt(At); continue; }
			FSpaceSmartObjectSlotDef& Slot = Def.Slots[At];
			Slot.EntryStandLocalM = Each.Entry; Slot.FacingLocal = FVector(0., Each.Faces, 0.);
			Slot.bHasSeatHip = Slot.bHasHandIK = Each.Hip.Z > 0.;
			Slot.SeatHipLocalM = Each.Hip; Slot.HandIKTargetLocalM = FVector::ZeroVector;
			if (Slot.bHasSeatHip) { Slot.HandIKTargetLocalM = Each.Hip+FVector(0., Each.Faces*.23, .22); continue; }
			if (Each.Faces*Each.Entry.Y > 0.) { Slot.PartnerSlotNames.Reset(); } // (to the window, their backs to each other)
			Slot.SlotKindMask = ESpaceSmartSlotKind::StandElevatorRide; Slot.SlotKindName = TEXT("stand_elevator_ride");
			Slot.ContextualAnimPath = TEXT("/Game/Animation/Contextual/CA_Stand_ElevatorWait"); Slot.ActivityTags = {TEXT("Interact.Commute")};
		}
		for (const FMoved& Each : Moved)
		{
			if (Def.PartId != Each.Part) { continue; }
			const int32 At = Def.Slots.IndexOfByPredicate([&](const FSpaceSmartObjectSlotDef& Slot) { return Slot.SlotName == Each.Slot && FMath::Abs(Slot.EntryStandLocalM.Y-Each.WasY) < .002; });
			if (At == INDEX_NONE) { continue; }
			if (Each.Faces == 0.) { Def.Slots.RemoveAt(At); continue; }
			FSpaceSmartObjectSlotDef& Slot = Def.Slots[At];
			Slot.EntryStandLocalM = Each.Entry; Slot.FacingLocal = FVector(0., Each.Faces, 0.); Slot.HandIKTargetLocalM = Each.Hand; Slot.bHasHandIK = true;
		}
	}

	/** Taken from the models by eye, on purpose not from the registry: a place that agrees with itself can still be at the wrong side. */
	struct FFront { const TCHAR* Part; double Y; };
	static const FFront Fronts[] = {
		{TEXT("mkf_street_kiosk_counter_4m"), -1.},
		{TEXT("mkl_vending_dispenser_unit"), -1.},
		{TEXT("mku_grimy_vending_kiosk_2m"), -1.},
		{TEXT("mktr_ticket_holo_kiosk_2m"), -1.},
		{TEXT("fs_market_stall_4m"), 1.},
		{TEXT("sh2_bazaar_salvage_stall_4m"), 1.},
		{TEXT("mku_blackmarket_stall_canopy_4m"), -1.},
		{TEXT("mku_noodle_bar_counter_4m"), -1.},
		{TEXT("fs_int_bar_counter_4m"), 1.},
		{TEXT("mkhs_upscale_cocktail_bar_4m"), -1.},
		{TEXT("arch_checkout_pos_counter"), -1.},
		{TEXT("fs_int_workbench_tech_4m"), 1.},
		{TEXT("mkf_tool_workbench_4m"), -1.},
		{TEXT("mkh_armor_workbench_station"), -1.},
		{TEXT("mk_int_tactical_console"), -1.},
		{TEXT("mkl_personal_workstation_desk"), -1.},
		{TEXT("mkst_public_comm_booth_pod_3m"), -1.},
		{TEXT("arch_wall_terminal_screen"), -1.},
		{TEXT("arch_cluttered_desk_gritty"), -1.},
		{TEXT("arch_exec_desk_walnut"), -1.},
		{TEXT("arch_kitchen_counter_compact"), -1.},
	};

	/** Has whoever uses it the front before them, and whoever sells the back? Nothing said for pieces that have no one front. */
	inline TOptional<bool> Holds(const FSpacePropInteractionDef& Def, const FSpaceSmartObjectSlotDef& Slot)
	{
		for (const FFront& Each : Fronts)
		{
			if (Def.PartId != Each.Part) { continue; }
			const double Side = (Slot.SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter) ? -Each.Y : Each.Y;
			const FVector& P = Slot.bHasSeatHip ? Slot.SeatHipLocalM : Slot.EntryStandLocalM;
			return P.Y*Side > .05 && Slot.FacingLocal.Y*Side < -.8;
		}
		return {};
	}
}
