#pragma once

#include "SpaceStreetPaths.h"
#include "SpaceStreetVisit.h"
#include <iterator>

// Every route is a continuous walk. Decisions depend on the real state
// left by the last visit, never a forced appointment or traffic phase.
namespace StreetWalk
{
	enum class EAct
	{
		Walk, Request, WaitGap, WaitBrake, WaitAway, Bell, Bundle, Print, Read, Seat,
		Tin, HoldLid, SetWheel, Reject, Send, Receipt, Load, Depart,
		Volunteer, Binding, Return, Blend, Guess, Harvest, Letter, Address, Relay
	};

	template<class Write>
	void Each(int Id,bool Crew,bool Edition,const StreetVisit::FSession& Saved,Write Add)
	{
		using namespace StreetPaths;
		using StreetVisit::ELetter;
		using A=EAct;
		auto At=[&](FAt Floor,FAt Aim,const char* Shot,double Hold=1.15,A Act=A::Walk,int Code=0)
		{
			Add(Floor,Aim,Shot,Hold,Act,Code);
		};
		auto Step=[&](FAt Foot)
		{
			Add(Foot,Foot,"",.0,A::Walk,0);
		};
		auto Path=[&](const auto& Way,int From,int To)
		{
			for (int K=From;;K+=From<To ? 1 : -1)
			{
				Step(Way[K]);
				if (K==To) { break; }
			}
		};
		auto Stop=[&](FAt Foot,FAt Host,const char* Shot,A Act,int Code=0)
		{
			Host.Z+=1.549;
			if (Crew) { At(Foot,Host,Shot,1.211,Act,Code); }
			else { At(Foot,Host,Shot,1.34); }
		};
		const FAt Appeal={432.633,912.827,13.73};
		auto PaperRun=[&]()
		{
			At(Library[4],{430.84,902.451,17.416},"front");
			Path(Library,5,10);
			At(Appeal,Bell,"bell",.859,A::Bell);
			Path(Delivery,0,11);
			At(Delivery[11],Issue,"hatch",.78,A::Bundle);
			Path(Delivery,10,0);
			if (Crew) { Stop(Library[10],Librarian,"paper",A::Binding); }
			Path(Gallery,1,4);
			At(Gallery[4],{442.,917.1,19.248},"climb",1.34);
			Path(Gallery,5,6);
			At(Gallery[6],{428.81,917.659,19.118},"gallery");
			Path(Gallery,7,8);
			At(Gallery[8],Press,"crank",1.014,A::Print);
		};
		auto Posting=[&](bool Wrong)
		{
			At(Letter[0],{ -56.8,348.62,6.056 },"dispatch",1.52);
			Path(Letter,1,4);
			if (!Saved.bOrder) { Stop(Letter[4],Postal,"post",A::Letter); }
			Path(Dial,1,3);
			if (Wrong) { At(Dial[3],Lever,"wrong",.891,A::Reject); }
			if (Saved.Bin==0) { At(Dial[3],Wheel,"gallery",1.327,A::SetWheel,1); }
			if (Saved.Bin!=2) { At(Dial[3],Wheel,"six",1.162,A::SetWheel,2); }
			At(Dial[3],Lever,"addressed",1.192,A::Send);
		};
		auto Collect=[&]()
		{
			if (Saved.Letter==ELetter::Cradle)
			{
				Posting(false);
				Path(Drop,1,5);
			}
			else
			{
				At(Drop[2],{-65.192,343.178,7.811},"street",1.225);
				Path(Drop,3,5);
			}
			At(Drop[5],Outbox,"box",.94,A::Receipt);
		};

		switch (Id)
		{
		case 292:
		case 297:
		{
			const auto* Paints=Id==292 ? Archive : Courts;
			int Offset=Id==292 ? 0 : 4;
			const auto Edge=Paints[0];
			At(Edge,{Edge.X+18.,887.,16.443},"road",2.256);
			At(Paints[1],Buttons[Offset+3],"first",1.026,A::Request,Offset+3);
			At(Paints[2],Buttons[Offset],"second",1.148,A::Request,Offset);
			Step(Paints[3]);
			At(Paints[4],Id==292 ? FAt{430.839,894.16,20.241} : FAt{509.216,879.629,14.641},"north",2.832);
			break;
		}
		case 293:
			At(GiveWay[0],{375.28,884.72,12.875},"before",1.628);
			At(GiveWay[1],{379.196,884.731,12.874},"edge",.51,A::WaitGap);
			At(GiveWay[2],{393.418,884.731,11.937},"lane",.631,A::WaitBrake);
			Path(GiveWay,1,0);
			At(GiveWay[0],{360.717,884.731,12.741},"release",.632,A::WaitAway);
			break;
		case 294:
			At(Archive[4],{430.839,894.16,20.241},"facade",1.817);
			Step({414.223,892.452,11.58});
			Path(Library,1,4);
			At(Library[4],{409.91,878.63,14.748},"balcony",1.681);
			Path(Library,5,9);
			At(Library[9],{427.222,914.576,16.245},"public",1.387);
			if (Crew) { Stop(Library[10],Librarian,"clerk",A::Volunteer); }
			else { Step(Library[10]); At(Appeal,Bell,"desk",1.316,A::Bell); }
			break;
		case 295:
			PaperRun();
			break;
		case 296:
			At(Library[9],{422.05,911.066,15.396},"stacks",1.351);
			Path(WestWing,1,2);
			Path(ChairPath,1,3);
			At(ChairPath[3],ChairAims[0],"seat",1.09,A::Seat);
			Path(ChairPath,2,0);
			Path(WestWing,3,6);
			At(WestWing[6],{425.755,919.517,15.319},"west",1.892);
			break;
		case 298:
			At(Tea[0],{-354.876,809.225,25.944},"lane",1.844);
			Step(Tea[1]);
			At(Tea[1],{-346.445,802.177,25.233},"terrace",1.764);
			Step(Tea[2]);
			At(Tea[2],{-351.321,816.17,26.14},"shutters",1.752);
			Step(Tea[3]);
			Stop(Tea[4],TeaBuyer,"buyer",A::Blend);
			break;
		case 299:
			At(Tea[2],{-351.79,818.9,25.564},"shop",1.66);
			Step(Tea[3]);
			Stop(Tea[4],TeaBuyer,"challenge",A::Blend);
			for (int Choice=0; Choice<2; ++Choice)
			{
				Path(Tasting,1,2);
				At(Tasting[2],Tins[Choice],Choice==0 ? "peel" : "moss",.759,A::Tin,Choice);
				Step(Tasting[1]);
				Stop(Tasting[0],TeaBuyer,Choice==0 ? "orange" : "rain",A::Guess,Choice);
			}
			break;
		case 300:
			At(TeaNeighbour[10],{-354.779,785.338,25.168},"saffron",1.388);
			Path(TeaNeighbour,9,4);
			At(TeaNeighbour[4],{-349.,805.,25.885},"tables",1.665);
			Path(TeaNeighbour,3,0);
			Step(Tea[3]);
			Stop(Tea[4],TeaBuyer,"harvest",A::Harvest);
			Path(TeaDoor,1,3);
			At(TeaDoor[3],{-356.433,809.02,25.841},"arcade",1.944);
			break;
		case 301:
			At(Parasol[3],{-348.345,802.77,24.934},"garden",2.);
			Path(Parasol,2,0);
			Path(TeaDoor,3,0);
			Step(Tasting[1]);
			At(Tasting[2],Tins[2],"ember",.871,A::Tin,2);
			At(Tasting[2],Tins[2],"dry",1.278,A::HoldLid,2);
			Step(Tasting[1]);
			Step(Tea[3]);
			At(Tea[2],{-342.109,804.081,25.673},"quay",1.891);
			break;
		case 302:
			At(Yard[2],{-66.039,348.617,6.237},"postal",1.786);
			Path(Yard,1,0);
			At(Letter[1],{-62.561,348.345,7.666},"sign",1.214);
			Path(Letter,2,3);
			At(Letter[3],{-55.035,347.876,5.712},"booth",1.156);
			Stop(Letter[4],Postal,"request",A::Letter);
			break;
		case 303:
			Posting(true);
			At(Dial[3],{-61.444,343.226,7.418},"tube",1.661);
			break;
		case 304:
			Collect();
			Path(Drop,4,2);
			Path(Letter,3,4);
			Stop(Letter[4],Postal,"brother",A::Address);
			break;
		case 305:
			if (Saved.Letter!=ELetter::Read) { Collect(); }
			else { At(Drop[5],Outbox,"receipt",.922); }
			Path(Depot,1,3);
			At(Depot[3],Packet,"load",.823,A::Load);
			At(Depot[3],{-75.674,357.557,5.282},"farewell",1.103,A::Depart);
			break;
		case 306:
			At(Archive[4],{397.016,875.748,14.194},"traffic",1.843);
			At(Archive[5],Buttons[1],"crossing",1.136,A::Request,1);
			Path(News,0,3);
			At(News[3],{378.768,892.888,13.074},"stall",1.386);
			Path(News,4,9);
			At(News[9],{405.774,883.769,14.459},"morning",2.866);
			break;
		case 307:
			if (!Edition)
			{
				PaperRun();
				Path(Gallery,7,0);
			}
			else
			{
				At(Library[4],{430.84,901.77,16.471},"again",1.957);
				Path(Library,5,10);
			}
			Stop(Library[10],Librarian,"return",A::Return);
			Path(Gallery,1,8);
			At(Gallery[8],Press,"archived",1.4,A::Read);
			break;
		}
	}
}
