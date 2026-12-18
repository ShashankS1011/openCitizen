#pragma once

#include "SpaceRainStair.h"
#include "SpaceRainMeter.h"

// Metres in the surveyed frame of the exchange. The CPU clearance test
// runs each of these exact walks for all three assignments with and
// without staff. No resident, door, clock or valve is driven by the route.
namespace RainWalk
{
	using Rain::EUse;
	using Rain::EPost;
	using P=RainStair::Point;
	enum class Act
	{
		Look, Work, Ask, Issue, Help, Return, Select, Wrong, Short, Overflow,
		Measure, Seal, Deliver, Tea, Seat, Sip
	};
	struct Mark
	{
		P Foot,Face;
		const char* Name;
		double Wait;
		Act Task;
		EUse Item;
		EPost Staff;
	};
	inline constexpr P Street{7.097,21.384,-3.38}, Door{6.701,19.891,-3.38}, Ground{6.691,17.203,-3.325};
	inline constexpr P Step{5.826,17.097,-3.325}, Fill{5.492,15.835,-3.325}, Wash{5.489,12.490,-3.325};
	inline constexpr P Red{4.788,15.873,-3.325}, Slip{3.978,15.074,-3.325}, Back{-.016,15.021,-3.325};
	inline constexpr P Shade{-.014,12.58,-3.325}, Press{.154,12.598,-3.325}, Tray{.128,11.622,-1.859};
	inline constexpr P Market{-1.997,-3.967,.0}, Square{1.924,-4.019,.0}, Shop{5.921,-3.998,.05};
	inline constexpr P Clay{5.831,-1.633,.05}, Wheel{5.733,-.284,.05};
	inline constexpr P Arch{-2.026,-.424,.004}, Queue{-.042,-.569,.004}, Board{-2.052,.026,.004};
	inline constexpr P West{-1.723,.291,.004}, Near{-1.723,1.717,.004}, Far{-1.723,2.451,.10};
	inline constexpr P Lamps{-1.723,6.45,.10}, Bells{-1.723,11.934,.10}, Dial{2.097,12.527,.10};
	inline constexpr P Lever{2.097,11.292,1.426}, Pivot{5.826,12.457,.10}, Landing{5.826,16.052,.10};
	inline constexpr P Blue{-1.721,13.272,.10}, Art{-1.566,15.874,.10}, Loom{-.934,16.079,.10};
	inline constexpr P Maker{1.303,16.117,.10}, Upper{5.826,13.302,3.7}, Yard{6.341,16.467,3.7};
	inline constexpr P Path{5.826,8.899,3.7}, Crest{-1.723,8.899,3.7}, Table{-1.723,5.113,3.7};
	inline constexpr P Drink{1.961,5.149,3.7}, Bay{5.931,5.055,3.7}, Cushion{5.942,1.889,3.719};
	inline constexpr double Glass[]={7.,8.963,10.929};

	template<typename F>
	void Route(int Id,bool Crew,int Order,F&& Add)
	{
		const auto Stop=[&](P Foot,P Look,const char* Label,double Seconds,Act Task=Act::Look,
			EUse Touch=EUse::None,EPost Host=EPost::Other)
		{
			Add(Mark{Foot,Look,Label,Seconds,Task,Touch,Host});
		};
		const auto Via=[&](P Foot){ Stop(Foot,{},"",.0); };
		const auto Flight=[&](bool High,bool Up)
		{
			using namespace RainStair;
			const double Y=High ? UpperY : LowerY;
			const double A=Y+(High ? -Lane : Lane),B=Y-(High ? -Lane : Lane);
			const double Lo=High ? Middle : RainStair::Ground, Hi=High ? Roof : Middle;
			const double Mid=(Lo+Hi)*.5;
			const P Walk[]={{5.826,A,Lo},{First,A,Lo},{Last,A,Mid},{Turn,A,Mid},
				{Turn,B,Mid},{Last,B,Mid},{First,B,Hi},{5.826,B,Hi}};
			for (int I=0;I<8;++I) { Via(Walk[Up ? I : 7-I]); }
		};
		const auto Begin=[&]()
		{
			if (Crew && Id!=226)
			{
				Stop(Queue,{2.313,-.569,1.595},"slip",1.182,Act::Issue,EUse::None,EPost::Clerk);
			}
			else { Stop(Board,{-3.344,.061,1.316},"orders",1.182,Act::Issue,EUse::Orders); }
		};
		const auto Bridge=[&]()
		{
			Via(West); Via(Near); Via(Far);
			Stop(Lamps,{-1.528,13.191,2.203},"lantern",1.271);
			Via(Bells);
		};
		const auto Lower=[&]()
		{
			Via(Door); Via(Ground); Via(Step); Via(Fill);
		};
		const auto Scale=[&]()
		{
			Via(Slip); Via(Back); Via(Shade);
		};
		const auto Tap=[&](int I,const char* Label,Act Task)
		{
			const double X=Glass[I];
			Stop({X,12.49,-3.325},{X,11.336,-2.012},Label,.919,Task,
				static_cast<EUse>(int(EUse::Indigo)+I));
		};
		const auto Roof=[&]()
		{
			Via(Path); Stop(Crest,{-.863,3.805,5.415},"roof",1.382); Via(Table);
		};
		const auto Serve=[&](bool Tea)
		{
			const auto Action=Tea ? Act::Tea : Act::Deliver;
			Stop(Drink,Crew ? P{1.832,3.185,5.275} : P{1.943,4.414,4.861},Tea ? "tea" : "mint",1.161,
				Action,Crew ? EUse::None : EUse::Tea,Crew ? EPost::Server : EPost::Other);
		};

		switch (Id)
		{
		case 222:
			Stop(Market,{3.411,-2.012,2.683},"street",1.914);
			Via(Square); Stop(Shop,{6.524,-.42,1.871},"pottery",1.146); Via(Clay);
			Stop(Wheel,{6.48,-.327,1.338},"spindle",1.049,Act::Work,EUse::Wheel);
			Via(Clay); Via(Shop); Via(Square);
			Stop(Market,{3.411,-2.012,2.683},"return_street",1.385);
			Stop({-5.478,-4.425,.0},{.0,-1.524,2.414},"guild",1.726);
			Via(Market); Via(Arch);
			Begin();
			if (Crew)
			{
				Stop(Queue,{2.313,-.569,1.595},"advice",.947,Act::Help,EUse::None,EPost::Clerk);
				Stop(Queue,{2.313,-.569,1.595},"release",.943,Act::Return,EUse::None,EPost::Clerk);
			}
			else { Stop(Board,{-3.181,-.505,.966},"release",1.156,Act::Return,EUse::Return); }
			Stop(West,{-1.549,8.51,1.936},"gallery",1.96);
			break;
		case 223:
			Stop(Market,{-1.417,-1.196,2.274},"exchange",1.653);
			Via(Arch); Via(Board); Bridge(); Via(Blue);
			Stop(Art,{.847,17.443,1.554},"dye",1.89);
			Stop(Loom,{-2.473,16.394,1.49},"treadle",1.117,Act::Work,EUse::Loom);
			Stop(Maker,{.931,17.361,1.231},"boat",1.273,Act::Work,EUse::Book);
			if (Crew) { Stop(Maker,{2.639,17.201,1.692},"weaver",1.254,Act::Ask,EUse::None,EPost::Weaver); }
			Stop(Loom,{-2.451,16.485,1.397},"warp",1.995);
			break;
		case 224:
			Stop({3.881,21.555,-3.4},{6.896,18.021,.096},"facade",1.666);
			Stop(Street,{6.534,15.588,-1.486},"gate",1.248);
			Lower();
			Stop(Red,{4.445,17.403,-2.008},"glaze",1.06,Act::Work,EUse::Weigh);
			if (Crew) { Stop(Red,{3.573,16.574,-1.754},"potter",1.249,Act::Ask,EUse::None,EPost::Potter); }
			Via(Fill); Scale();
			Stop(Press,Tray,"mould",1.08,Act::Work,EUse::Press);
			Stop(Back,{.837,16.473,-1.846},"keeper",1.973);
			break;
		case 225:
			Stop(Street,{6.454,16.037,-1.444},"foyer",1.693);
			Via(Door); Via(Ground); Via(Step); Flight(false,true);
			Stop(Landing,{.254,16.09,1.513},"landing",1.909);
			Via(Pivot); Flight(true,true);
			Stop(Yard,{5.957,17.729,5.328},"wind",1.105,Act::Work,EUse::WindPress);
			Via(Upper); Via(Path);
			Stop(Crest,{2.309,3.797,5.379},"garden",1.945);
			break;
		case 226:
		case 229:
			Stop(Market,{-.12,-.935,2.416},"market",1.661);
			Via(Arch); Begin(); Bridge();
			Stop(Dial,Lever,"dial",1.332,Act::Select,EUse::Dial);
			Via(Pivot); Via(Landing); Flight(false,false); Via(Step); Via(Fill);
			Stop(Wash,{9.912,11.421,-1.678},"wells",1.462);
			if (Id==226)
			{
				Tap((Order+1)%3,"wrong",Act::Wrong);
				Tap(Order,"early",Act::Short);
				Tap(Order,"overflow",Act::Overflow);
			}
			Tap(Order,"measure",Act::Measure);
			Via(Wash); Via(Fill); Scale();
			Stop(Press,Tray,"wax",1.054,Act::Seal,EUse::Press);
			Via(Shade); Via(Back); Via(Slip); Via(Fill);
			if (Id==229 && Order==1)
			{
				Stop(Red,Crew ? P{3.573,16.574,-1.754} : P{4.445,17.403,-2.008},"kiln",1.182,
					Act::Deliver,Crew ? EUse::None : EUse::Weigh,Crew ? EPost::Potter : EPost::Other);
				Via(Fill);
			}
			Via(Step); Flight(false,true); Via(Landing);
			if (Id==226)
			{
				Via(Pivot); Via(Dial); Via(Bells); Via(Lamps); Via(Far); Via(Near); Via(West);
				Stop(Board,{-3.181,-.505,.966},"ledger",1.167,Act::Return,EUse::Return);
				Stop(Arch,{2.489,-.271,1.504},"counter",1.937);
				break;
			}
			if (Order==0)
			{
				Stop(Maker,Crew ? P{2.639,17.201,1.692} : P{.931,17.361,1.231},"cloth",1.182,
					Act::Deliver,Crew ? EUse::None : EUse::Book,Crew ? EPost::Weaver : EPost::Other);
				Via(Landing);
			}
			Via(Pivot); Flight(true,true); Via(Upper); Roof();
			if (Order==2) { Serve(false); }
			Serve(true);
			Stop(Drink,{-1.386,4.583,5.281},"taste",.736,Act::Sip);
			Stop(Bay,{1.383,4.158,5.117},"sunset",1.967);
			break;
		case 227:
			Stop(Upper,{5.966,17.154,4.935},"mint",1.655);
			Stop(Yard,{5.966,17.154,4.349},"press",1.102,Act::Work,EUse::WindPress);
			Via(Upper); Roof();
			Stop(Drink,{1.832,3.185,5.275},"roof_tea",1.601,Crew ? Act::Ask : Act::Look,
				EUse::None,Crew ? EPost::Server : EPost::Other);
			Via(Bay);
			Stop(Cushion,{5.942,1.269,4.129},"carpet",1.25,Act::Seat);
			Stop(Bay,{5.948,-2.362,4.697},"salon",2.17);
			break;
		case 228:
			Stop(Bay,{.767,3.749,5.436},"linen",1.515);
			Via(Drink); Via(Table); Via(Crest); Via(Path); Via(Upper); Flight(true,false);
			Stop(Pivot,{2.201,11.157,1.819},"clock",1.654);
			Via(Landing); Flight(false,false); Via(Step); Via(Ground); Via(Door);
			Stop(Street,{7.023,18.421,-1.891},"street",1.389);
			Stop({9.889,21.555,-3.38},{4.584,18.63,1.014},"eaves",2.051);
			break;
		default: break;
		}
	}
}
