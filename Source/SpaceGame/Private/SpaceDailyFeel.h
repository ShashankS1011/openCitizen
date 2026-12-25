#pragma once

#include "SpaceDaily.h"

// What somebody's face has a reason for, by what they are at just now. A face is quiet unless there is one of these. Who draws the
// face takes it from FSpaceDailyLife::Feeling and gives it its own time to come and go. No engine types.
namespace SpaceDaily
{
	enum class EFeel : std::uint8_t { None, Smile, Laugh, Cross, Sorry, Fear, Effort, Weary, Think, Squint, Yawn };

	struct FFeel
	{
		EFeel Kind = EFeel::None;
		double Strength = 0.; // 0 to 1
	};

	inline FFeel FeelOf(const EAct Act)
	{
		switch (Act)
		{
		case EAct::LaughBelly: case EAct::LaughBack: return {EFeel::Laugh, 1.};
		case EAct::ClaspBoth: return {EFeel::Smile, .85};
		case EAct::Clasp: return {EFeel::Smile, .65};
		case EAct::Wave: return {EFeel::Smile, .6};
		case EAct::GiveTake: case EAct::HandOnHeart: return {EFeel::Smile, .5};
		case EAct::NodTo: case EAct::NodHand: return {EFeel::Smile, .35};
		// (Whoever serves: at the moment it is put down or handed over, not all the while.)
		case EAct::Serve: case EAct::HandOver: case EAct::TraySet: case EAct::TraySetBowl: case EAct::PlateSet: case EAct::GiveOut: return {EFeel::Smile, .4};
		case EAct::ArgueJab: return {EFeel::Cross, .9};
		case EAct::ArguePalms: return {EFeel::Cross, .6};
		case EAct::Pardon: return {EFeel::Sorry, .4};
		case EAct::KneelFriend: return {EFeel::Sorry, .75};
		case EAct::BackOff: case EAct::BackOffOne: return {EFeel::Fear, .75};
		case EAct::PanelHeave: return {EFeel::Effort, .8};
		case EAct::PanelWrench: case EAct::FloorWrench: case EAct::RollShoulder: case EAct::Stretch: case EAct::StretchUp: case EAct::StretchTwist: return {EFeel::Effort, .3};
		case EAct::WipeBrow: return {EFeel::Weary, .5};
		case EAct::Yawn: return {EFeel::Yawn, 1.};
		case EAct::ShopThink: case EAct::PanelThink: case EAct::ScratchHead: return {EFeel::Think, .4};
		case EAct::WatchSky: case EAct::RainArm: case EAct::RainCollar: case EAct::RainHug: return {EFeel::Squint, .5};
		default: return {};
		}
	}
}
