/*jshint esversion: 11 */

// global variables
var output = null; // set output
var search = null;
var timestamp = Date.now(); // last updated timestamp
var index = null;
var last_id = null;
var last_type = null;
const updated_key = "gbfal-updated";
const bookmark_key = "gbfal-bookmark";
var bookmark_onclick = null;
const history_key = "gbfal-history";
var history_onclick = null;
const search_save_key = "gbfal-search";
var dummy_scene = [];
var no_speech_bubble_filter = [];
var audio = null;
var jukebox = null;

function init() // entry point, called by body onload
{
	// init var
	gbf.set_lookup_prefix({
		"e": GBFType.enemy,
		"q": GBFType.event,
		"sk": GBFType.skill,
		"fa": GBFType.fate,
		"b": GBFType.buff,
		"fr": GBFType.free,
		"m1": GBFType.story0,
		"m2": GBFType.story1,
		"sd": GBFType.shield,
		"ma": GBFType.manatura
	});
	bookmark_onclick = index_onclick;
	history_onclick = index_onclick;
	output = document.getElementById('output');
	
	// open tab
	open_tab('index'); // set to this tab by default
	
	// get json
	Promise.all([
		fetchJSON("json/config.json?" + timestamp),
		fetchJSON("json/changelog.json?" + timestamp)
	]).then((values) => {
		let config = values[0];
		let changelog = values[1];
		if(config == null) // GBFAL is broken
		{
			crash();
		}
		else
		{
			load(config, changelog);
		}
	});
}

function load(config, changelog)
{
	let stat_string = "";
	if(config.dummy_scene)
		dummy_scene = config.dummy_scene;
	if(config.no_speech_bubble_filter)
		no_speech_bubble_filter = config.no_speech_bubble_filter;
	if(config.hasOwnProperty("banned"))
	{
		gbf.banned_ids = config.banned;
	}
	if(changelog)
	{
		timestamp = changelog.timestamp; // start the clock
		clock(); // start the clock
		if(changelog.hasOwnProperty("stat")) // save stat string
			stat_string = changelog.stat;
		if(changelog.hasOwnProperty("issues")) // write issues if any
		{
			issues(changelog);
		}
		if(config.hasOwnProperty("help_form"))
		{
			help_form = config.help_form;
		}
		if(help_form && changelog.hasOwnProperty("help") && changelog.help)
		{
			help_wanted(config);
		}
	}
	fetchJSON("json/data.json?" + timestamp).then((value) => {
		index = value;
		if(index == null)
		{
			crash();
		}
		else
		{
			start(config, changelog);
		}
	});
	fetchJSON("../GBFML/json/jukebox.json").then((value) => {
		let node = document.getElementById("jukebox");
		jukebox = new AudioJukeboxPlayer(node, value);
		document.getElementById("tab-jukebox").style.display = "";
	});
}

function start(config, changelog)
{
	search = new Search(
		document.getElementById("filter"),
		{
			search_result_node:document.getElementById("search-area"),
			storage_key:search_save_key,
			search_filters:{
				"wpn":["Weapon", GBFType.weapon],
				"sum":["Summon", GBFType.summon],
				"cha":["Character", GBFType.character],
				"skn":["Skin", "skins"],
				"npc":["NPC", GBFType.npc],
				"job":["Protagonist", GBFType.job],
				"bss":["Enemy", GBFType.enemy],
				"evt":["Event", GBFType.event],
			},
			relation_enabled:[
				GBFType.weapon,
				GBFType.summon,
				GBFType.character,
				GBFType.npc,
				GBFType.job,
				GBFType.enemy,
			],
			allow_lookup:(config.allow_id_input ?? false),
			allow_search_param:true,
			evt_lookup:"evt_lookup"
		}
	);
	search.populate_search_area();
	search.load_url_param();
	init_lists(changelog, index_onclick);
	init_index(config, changelog, index_onclick);
	let id = get_url_params().get("id");
	if(id != null)
	{
		lookup(id);
	}
}

function index_onclick()
{
	if(window.event.ctrlKey) // open new window
	{
		window.open("?id="+this.onclickid, '_blank').focus();
	}
	else
	{
		window.scrollTo(0, 0);
		lookup(this.onclickid);
	}
}

// load the appropriate element when user does back or forward
window.addEventListener("popstate", (event) => {
	let id = get_url_params().get("id");
	if(id)
	{
		lookup(id);
	}
});

function lookup(id, allow_open=true) // check element validity and either load it or return search results
{
	try
	{
		let type = gbf.lookup_string_to_element(id);
		let target = null;
		// exception due to special events and fates
		if(type == GBFType.unknown)
		{
			if(id.length == 7 && id.substring(1) in index["events"])
				type = GBFType.event;
			else if(id.length == 6 && id.startsWith("fa") && id.substring(2) in index["fate"])
				type = GBFType.fate;
		}
		if(type != GBFType.unknown)
		{
			target = gbf.type_to_index(type);
			if(target == "characters" && gbf.is_character_skin(id))
			{
				target = "skins";
			}
			else if(target == null)
			{
				console.error("Unsupported type " + type);
			}
			if(gbf.is_banned(id))
				return false;
			id = gbf.remove_prefix(id, type);
		};
		// remove fav button before loading
		init_bookmark_button(false);
		// execute
		if(target != null)
		{
			if(id in index[target])
			{
				if(index[target][id] !== 0)
				{
					load_assets(id, index[target][id], type, target, true, allow_open);
					return true;
				}
				else
				{
					return load_dummy(id, type, target, allow_open);
				}
			}
			else if(!isNaN(id))
			{
				return load_dummy(id, type, target, allow_open);
			}
		}
	} catch(err) {
		console.error("Exception thrown", err.stack);
	}
	return false;
}

function load_dummy(id, type, target, allow_open)// minimal load of an element not indexed or not fully indexed, this is only intended as a cheap placeholder
{
	let data = null;
	switch(type)
	{
		case GBFType.weapon:
			data = [[id],["phit_" + id + ".png","phit_" + id + "_1.png","phit_" + id + "_2.png"],["sp_" + id + "_0_a.png","sp_" + id + "_0_b.png","sp_" + id + "_1_a.png","sp_" + id + "_1_b.png"]];
			break;
		case GBFType.summon:
			data = [[id,id + "_02"],["summon_" + id + "_01_attack_a.png","summon_" + id + "_01_attack_b.png","summon_" + id + "_01_attack_c.png","summon_" + id + "_01_attack_d.png","summon_" + id + "_02_attack_a.png","summon_" + id + "_02_attack_b.png","summon_" + id + "_02_attack_c.png"],["summon_" + id + "_01_damage.png","summon_" + id + "_02_damage.png"], []];
			break;
		case GBFType.character:
			data = [["npc_" + id + "_01.png","npc_" + id + "_02.png"],["phit_" + id + ".png"],["nsp_" + id + "_01_s2.png","nsp_" + id + "_02_s2.png", "nsp_" + id + "_01.png","nsp_" + id + "_02.png"],["ab_all_" + id + "_01.png", "ab_all_" + id + "_02.png"],["ab_" + id + "_01.png","ab_" + id + "_02.png"],["" + id + "_01","" + id + "_02"],["" + id + "_01","" + id + "_02"],dummy_scene,[],[]];
			break;
		case GBFType.partner:
			data = [["npc_" + id + "_01.png","npc_" + id + "_0_01.png","npc_" + id + "_1_01.png","npc_" + id + "_02.png","npc_" + id + "_0_02.png","npc_" + id + "_1_02.png"],["phit_" + id + ".png"],["nsp_" + id + "_01_s2.png","nsp_" + id + "_02_s2.png", "nsp_" + id + "_01.png","nsp_" + id + "_02.png"],["ab_all_" + id + "_01.png", "ab_all_" + id + "_02.png"],["ab_" + id + "_01.png","ab_" + id + "_02.png"],["" + id + "_01","" + id + "_01_0","" + id + "_01_1","" + id + "_02","" + id + "_02_0","" + id + "_02_1"]];
			break;
		case GBFType.npc:
			data = [true, dummy_scene, []];
			break;
		case GBFType.enemy:
			data = [[id],["enemy_" + id + "_a.png","enemy_" + id + "_b.png","enemy_" + id + "_c.png"],["raid_appear_" + id + ".png"],["ehit_" + id + ".png"],["esp_" + id + "_01.png","esp_" + id + "_02.png","esp_" + id + "_03.png"],["esp_" + id + "_01_all.png","esp_" + id + "_02_all.png","esp_" + id + "_03_all.png"]];
			break;
		case GBFType.skill:
			data = [[JSON.stringify(parseInt(id))]];
			break;
		case GBFType.buff:
			data = [[JSON.stringify(parseInt(id))],["","_1","_2","_10","_11","_101","_110","_111","_20", "_30","1","_1_1", "_2_1","_0_10","_1_10","_1_20","_2_10"]];
			break;
		default:
			return false;
	}
	if(data != null)
	{
		load_assets(id, data, type, target, false, allow_open);
		return true;
	}
	return false;
}

function reset_asset_tabs() // reset the tab state
{
	let tabcontent = document.getElementsByClassName("tab-asset-content");
	for(let i = 0; i < tabcontent.length; i++)
		tabcontent[i].style.display = "none";
	let tabbuttons = document.getElementsByClassName("tab-asset-button");
	for (let i = 0; i < tabbuttons.length; i++)
		tabbuttons[i].classList.toggle("active", false);
}

function open_asset_tab(name) // reset and then select a tab
{
	reset_asset_tabs();
	document.getElementById(name).style.display = "";
	document.getElementById("tab-"+name).classList.toggle("active", true);
}

function load_assets(id, data, type, target, indexed, allow_open)
{
	beep();
	if(typeof audio != "undefined" && audio != null && audio.player != null)
	{
		audio.player.pause();
	}
	audio = null;
	// save last_id
	let tmp_last_id = last_id;
	// headers
	let include_link = false; // if true, will add wiki links and extra links
	let extra_links = [];
	// content
	let pages = [];
	let files = null;
	// flags
	let keeptab = false; // add tab to DOM if true even if there is a single one
	let melee = false; // melee weapon flag
	
	switch(type)
	{
		case GBFType.weapon:
		{
			include_link = true;
			extra_links = [["Animations for " + id, "../GBFAP/assets/webp/icon.webp", "../GBFAP/?id="+id]]; // format is title, icon, link
			last_id = id; // update last id
			// tabs to display
			pages = [
				{
					name:"Arts",
					icon:"../GBFML/assets/webp/icon/journal.webp",
					assets:[
						{type:1, paths:[["sp/assets/weapon/b/", "png"]], index:DataIdx.WEAP_GENERAL}, // default is type 0, see further below for types
						{name:"Other Arts", paths:[["sp/assets/weapon/weapon_evolution/main/", "png"], ["sp/assets/weapon/g/", "png"], ["sp/gacha/header/", "png"]], index:DataIdx.WEAP_GENERAL, icon:"../GBFML/assets/webp/icon/other_category.webp"}
					]
				},
				{
					name:"Portraits",
					icon:"../GBFML/assets/webp/icon/portrait.webp",
					assets:[
						{type:1, paths:[["sp/assets/weapon/m/", "jpg"], ["sp/assets/weapon/s/", "jpg"], ["sp/assets/weapon/ls/", "jpg"]], index:DataIdx.WEAP_GENERAL, lazy:false}
					]
				},
				{
					name:"Sprites",
					icon:"../GBFML/assets/webp/icon/sprite.webp",
					assets:[
						{type:1, paths:[["sp/cjs/", "png"]], special_index:"sprite", lazy:false},
						{name:"Attack Effects", paths:[["sp/cjs/", "png"]], index:DataIdx.WEAP_PHIT, icon:"../GBFML/assets/webp/icon/auto.webp"},
						{name:"Charge Attack Effects", paths:[["sp/cjs/", "png"]], index:DataIdx.WEAP_SP, icon:"../GBFML/assets/webp/icon/ca.webp"}
					]
				},
				{
					name:"Others",
					icon:"../GBFML/assets/webp/icon/siero.webp",
					assets:[
						{type:1, paths:[["sp/gacha/cjs_cover/", "png"]], special_index:"recruit_header", hidden:true, lazy:false},
						{type:1, paths:[["sp/archaic/", ""]], special_index:"weapon_forge_header", hidden:true, lazy:false},
						{type:1, paths:[["sp/archaic/", ""]], special_index:"weapon_forge_portrait", hidden:true, lazy:false},
						{type:1, paths:[["sp/coaching/reward_npc/assets/", "png"]], special_index:"reward", hidden:true, lazy:false}
					]
				}
			];
			melee = (id[4] == "6");
			break;
		}
		case GBFType.shield:
		{
			last_id = "sd"+id; // last id must add prefix
			pages = [
				{
					name:"",
					icon:"",
					assets:[
						{type:1, paths:[["sp/cjs/shield_", "png"], ["sp/assets/shield/m/", "jpg"], ["sp/assets/shield/s/", "jpg"]], index:0}
					]
				}
			];
			break;
		}
		case GBFType.manatura:
		{
			last_id = "ma"+id;
			pages = [
				{
					name:"",
					icon:"",
					assets:[
						{type:1, paths:[["sp/cjs/familiar_", "png"], ["sp/assets/familiar/m/", "jpg"], ["sp/assets/familiar/s/", "jpg"]], index:0}
					]
				}
			];
			break;
		}
		case GBFType.summon:
		{
			include_link = true;
			extra_links = [["Animations for " + id, "../GBFAP/assets/webp/icon.webp", "../GBFAP/?id="+id]];
			last_id = id;
			pages = [
				{
					name:"Arts",
					icon:"../GBFML/assets/webp/icon/journal.webp",
					assets:[
						{type:1, paths:[["sp/assets/summon/b/", "png"]], index:DataIdx.SUM_GENERAL},
						{name:"Other Arts", paths:[["sp/assets/summon/summon_evolution/main/", "png"], ["sp/assets/summon/g/", "png"], ["sp/gacha/header/", "png"]], index:DataIdx.SUM_GENERAL, icon:"../GBFML/assets/webp/icon/other_category.webp"},
					]
				},
				{
					name:"Skycompass",
					icon:"../GBFML/assets/webp/icon/skycompass_alpha.webp",
					assets:[
						{type:2, paths:[["assets/archives/summons/", "/detail_l.png"], ["assets/archives/summons/", "/detail_s.png"], ["assets/archives/summons/", "/list.png"]], special_index:"skycompass_base"}
					]
				},
				{
					name:"Home",
					icon:"../GBFML/assets/webp/icon/home.webp",
					assets:[
						{type:1, paths:[["sp/assets/summon/my/", "png"]], index:DataIdx.SUM_GENERAL, home:true}
					]
				},
				{
					name:"Portraits",
					icon:"../GBFML/assets/webp/icon/portrait.webp",
					assets:[
						{type:1, paths:[["sp/assets/summon/m/", "jpg"], ["sp/assets/summon/s/", "jpg"], ["sp/assets/summon/party_main/", "jpg"], ["sp/assets/summon/party_sub/", "jpg"], ["sp/assets/summon/detail/", "png"]], index:DataIdx.SUM_GENERAL, lazy:false},
						{name:"Battle Portraits", paths:[["sp/assets/summon/raid_normal/", "jpg"], ["sp/assets/summon/btn/", "png"]], index:DataIdx.SUM_GENERAL, icon:"../GBFML/assets/webp/icon/battle.webp"}
					]
				},
				{
					name:"Sprites",
					icon:"../GBFML/assets/webp/icon/sprite.webp",
					assets:[
						{name:"Summon Call Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.SUM_CALL, icon:"../GBFML/assets/webp/icon/summon_call.webp"},
						{name:"Summon Damage Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.SUM_DAMAGE, icon:"../GBFML/assets/webp/icon/summon_call.webp"},
						{name:"Home Page Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.SUM_MYPAGE, icon:"../GBFML/assets/webp/icon/home.webp"}
					]
				},
				{
					name:"Others",
					icon:"../GBFML/assets/webp/icon/siero.webp",
					assets:[
						{type:1, paths:[["sp/assets/summon/qm/", "png"]], special_index:"quest_portrait", hidden:true, lazy:false}
					]
				}
			];
			break;
		}
		case GBFType.character:
		{
			include_link = true;
			extra_links = [["Animations for " + id, "../GBFAP/assets/webp/icon.webp", "../GBFAP/?id="+id]];
			last_id = id;
			pages = [
				{
					name:"Arts",
					icon:"../GBFML/assets/webp/icon/journal.webp",
					assets:[
						{type:1, paths:[["sp/assets/npc/zoom/", "png"]], index:DataIdx.CHARA_GENERAL, form:false, open:allow_open},
						{name:"Journal Arts", paths:[["sp/assets/npc/b/", "png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/journal.webp", form:false},
						{name:"Gacha Arts", paths:[["sp/gacha/npcjoincutin/", "png"]], special_index:"gacha_join", icon:"../GBFML/assets/webp/icon/crystal.webp", form:false},
						{name:"Cut-in Arts", paths:[["sp/assets/npc/cutin_special/", "jpg"], ["sp/assets/npc/raid_chain/", "jpg"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/cb.webp", form:false},
						{name:"Miscellaneous Arts", paths:[["sp/assets/npc/npc_evolution/main/", "png"], ["sp/assets/npc/gacha/", "png"], ["sp/cjs/npc_get_master_", "png"], ["sp/assets/npc/add_pose/", "png"]], index:DataIdx.CHARA_SD, icon:"../GBFML/assets/webp/icon/other_category.webp", form:false}
					]
				},
				{
					name:"High Definition",
					icon:"../GBFML/assets/webp/btn_plus.webp",
					assets:[
						{name:"Profile Room", paths:[["sp/assets/npc/profile/", "png"]], icon:"../GBFML/assets/webp/icon/home.webp", index:DataIdx.CHARA_GENERAL, lazy:true},
						{type:2, name:"Skycompass", paths:[["assets/customizes/characters/1138x1138/", ".png"]], icon:"../GBFML/assets/webp/icon/skycompass_alpha.webp", index:DataIdx.CHARA_GENERAL, lazy:true}
					]
				},
				{
					name:"Home",
					icon:"../GBFML/assets/webp/icon/home.webp",
					assets:[
						{type:1, paths:[["sp/assets/npc/my/", "png"]], index:DataIdx.CHARA_GENERAL, form:false, home:true}
					]
				},
				{
					name:"Portraits",
					icon:"../GBFML/assets/webp/icon/portrait.webp",
					assets:[
						{type:1, paths:[["sp/assets/npc/m/", "jpg"], ["sp/assets/npc/s/", "jpg"], ["sp/assets/npc/f/", "jpg"], ["sp/assets/npc/f/", "png"], ["sp/assets/npc/qm/", "png"], ["sp/assets/npc/quest/", "jpg"], ["sp/assets/npc/t/", "png"], ["sp/assets/npc/result_lvup/", "png"], ["sp/assets/npc/detail/", "png"], ["sp/assets/npc/sns/", "jpg"]], index:DataIdx.CHARA_GENERAL, form:false},
						{name:"Battle Portraits", paths:[["sp/assets/npc/raid_normal/", "jpg"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/battle.webp"},
						{name:"Fire Outfit", paths:[["sp/assets/npc/s/skin/", "_s1.jpg"], ["sp/assets/npc/f/skin/", "_s1.jpg"], ["sp/assets/npc/t/skin/", "_s1.png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/fire.webp", form:false},
						{name:"Water Outfit", paths:[["sp/assets/npc/s/skin/", "_s2.jpg"], ["sp/assets/npc/f/skin/", "_s2.jpg"], ["sp/assets/npc/t/skin/", "_s2.png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/water.webp", form:false},
						{name:"Earth Outfit", paths:[["sp/assets/npc/s/skin/", "_s3.jpg"], ["sp/assets/npc/f/skin/", "_s3.jpg"], ["sp/assets/npc/t/skin/", "_s3.png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/earth.webp", form:false},
						{name:"Wind Outfit", paths:[["sp/assets/npc/s/skin/", "_s4.jpg"], ["sp/assets/npc/f/skin/", "_s4.jpg"], ["sp/assets/npc/t/skin/", "_s4.png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/wind.webp", form:false},
						{name:"Light Outfit", paths:[["sp/assets/npc/s/skin/", "_s5.jpg"], ["sp/assets/npc/f/skin/", "_s5.jpg"], ["sp/assets/npc/t/skin/", "_s5.png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/light.webp", form:false},
						{name:"Dark Outfit", paths:[["sp/assets/npc/s/skin/", "_s6.jpg"], ["sp/assets/npc/f/skin/", "_s6.jpg"], ["sp/assets/npc/t/skin/", "_s6.png"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/dark.webp", form:false}
					]
				},
				{
					name:"Sprites",
					icon:"../GBFML/assets/webp/icon/sprite.webp",
					assets:[
						{type:1, paths:[["sp/gacha/assets/balloon_s/", "png"], ["sp/assets/npc/sd/", "png"]], index:DataIdx.CHARA_SD, form:false, lazy:false},
						{name:"Sprite Sheets", paths:[["sp/cjs/", "png"]], icon:"../GBFML/assets/webp/icon/spritesheet.webp", index:DataIdx.CHARA_SPRITE},
						{name:"Attack Effect Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_PHIT, icon:"../GBFML/assets/webp/icon/auto.webp"},
						{name:"Charge Attack Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_SP, icon:"../GBFML/assets/webp/icon/ca.webp"},
						{name:"AOE Skill Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_AB_ALL, icon:"../GBFML/assets/webp/icon/skill.webp"},
						{name:"Single Target Skill Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_AB, icon:"../GBFML/assets/webp/icon/skill.webp"},
						{name:"Home Page Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_MYPAGE, icon:"../GBFML/assets/webp/icon/home.webp"}
					]
				},
				{
					name:"Scenes",
					icon:"../GBFML/assets/webp/icon/scene.webp",
					assets:[
						{type:3, index:DataIdx.CHARA_SCENE, bubble:0},
						{type:3, index:DataIdx.CHARA_SCENE, bubble:1}
					]
				},
				{
					name:"Audios",
					icon:"../GBFML/assets/webp/icon/audio.webp",
					assets:[
						{type:5, index:DataIdx.CHARA_SOUND}
					]
				},
				{
					name:"Others",
					icon:"../GBFML/assets/webp/icon/siero.webp",
					assets:[
						{name:"Fate Episode Reward", paths:[["sp/assets/npc/reward/", "png"]], special_index:"reward", icon:"../GBFML/assets/webp/icon/fate_episode.webp", form:false, hidden:true, lazy:false},
						{name:"Recruit Arts", paths:[["sp/cjs/npc_get_master_", "png"]], special_index:"character_unlock", icon:"../GBFML/assets/webp/icon/recruit.webp", form:false, hidden:true, lazy:false},
						{name:"News Art", paths:[["sp/banner/notice/update_char_", "png"]], index:DataIdx.CHARA_SD, icon:"../GBFML/assets/webp/icon/news.webp", form:false, hidden:true, lazy:false},
						{name:"Result Popup", paths:[["sp/result/popup_char/", "png"]], special_index:"character_popup", icon:"../GBFML/assets/webp/icon/result.webp", form:false, hidden:true, lazy:false},
						{name:"Custom Skill Previews", paths:[["sp/assets/npc/sd_ability/", "png"]], special_index:"custom_outfit_skill", icon:"../GBFML/assets/webp/icon/custom.webp", form:false, hidden:true, lazy:false},
						{name:"Siero's Academy", paths:[["sp/coaching/chara/", "png"], ["sp/coaching/reward_npc/assets/", "jpg"], ["sp/coaching/reward_npc/assets/name_", "png"]], special_index:"reward", icon:"../GBFML/assets/webp/icon/siero.webp", form:false, hidden:true, lazy:false},
						{name:"Other Arts", paths:[["sp/shop/prebuiltset/assets/chara/", ".png"]], special_index:"reward", icon:"../GBFML/assets/webp/icon/other_category.webp", form:false, hidden:true, lazy:false},
					]
				}
			];
			// extra files for eternals
			if(gbf.eternals().includes(id))
			{
				pages[7].assets[pages[7].assets.length - 1].paths.push(["sp/coaching/assets/eternals/", "png"]);
				pages[7].assets.push(
					{name:"Records of the Ten", paths:[["sp/event/common/terra/top/assets/story/btnbnr_", "_01.png"], ["sp/event/common/terra/top/assets/quest/btnbnr_", ".png"], ["sp/event/common/terra/top/assets/quest/btnbnr_", "_joined.png"]], special_index:"reward", icon:"../GBFML/assets/webp/icon/records_of_the ten.webp", form:false, lazy:false}
				);
			}
			// extra files for evokers
			else if(gbf.evokers().includes(id))
			{
				pages[7].assets[pages[7].assets.length - 1].paths.push(["sp/coaching/assets/evokers/", "png"], ["sp/coaching/reward_itemset/pop_setting/", "png"]);
			}
			break;
		}
		case GBFType.partner:
		{
			keeptab = true;
			include_link = true;
			last_id = id;
			pages = [
				{
					name:"Portraits",
					icon:"../GBFML/assets/webp/icon/portrait.webp",
					assets:[
						{name:"Party Portraits", paths:[["sp/assets/npc/quest/", "jpg"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/portrait.webp", form:false, open:allow_open},
						{name:"Battle Portraits", paths:[["sp/assets/npc/raid_normal/", "jpg"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/battle.webp"},
						{name:"Cut-in Arts", paths:[["sp/assets/npc/cutin_special/", "jpg"], ["sp/assets/npc/raid_chain/", "jpg"]], index:DataIdx.CHARA_GENERAL, icon:"../GBFML/assets/webp/icon/cb.webp", form:false}
					]
				},
				{
					name:"Sprites",
					icon:"../GBFML/assets/webp/icon/sprite.webp",
					assets:[
						{name:"Sprite Sheets", paths:[["sp/cjs/", "png"]], icon:"../GBFML/assets/webp/icon/spritesheet.webp", index:DataIdx.CHARA_SPRITE},
						{name:"Attack Effect Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_PHIT, icon:"../GBFML/assets/webp/icon/auto.webp"},
						{name:"Charge Attack Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_SP, icon:"../GBFML/assets/webp/icon/ca.webp"},
						{name:"AOE Skill Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_AB_ALL, icon:"../GBFML/assets/webp/icon/skill.webp"},
						{name:"Single Target Skill Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.CHARA_AB, icon:"../GBFML/assets/webp/icon/skill.webp"}
					]
				}
			];
			break;
		}
		case GBFType.npc:
		{
			keeptab = true
			include_link = true;
			last_id = id;
			pages = [
				{
					name:"Arts",
					icon:"../GBFML/assets/webp/icon/journal.webp",
					assets:[
						{type:1, paths:[["sp/assets/npc/m/", "jpg"],["sp/assets/npc/zoom/", "png"],["sp/assets/npc/b/", "png"]], special_index:"use_files", open:allow_open, hidden:true, lazy:false},
						{type:3, index:DataIdx.NPC_SCENE, bubble:0},
						{type:3, index:DataIdx.NPC_SCENE, bubble:1}
					]
				},
				{
					name:"Audios",
					icon:"../GBFML/assets/webp/icon/audio.webp",
					assets:[
						{type:5, index:DataIdx.NPC_SOUND, name:"Audios", icon:"../GBFML/assets/webp/icon/audio.webp", open:allow_open}
					]
				}
			];
			if(
				data[DataIdx.NPC_SOUND].length > 0
				&& !data[DataIdx.NPC_JOURNAL]
				&& data[DataIdx.NPC_SCENE].length == 0
			)
			{
				// remove art section for voice-only npc
				pages.splice(0, 1);
			}
			files = [id + "_01"];
			break;
		}
		case GBFType.enemy:
		{
			include_link = true;
			extra_links = [["Animations for " + id, "../GBFAP/assets/webp/icon.webp", "../GBFAP/?id="+id]];
			last_id = "e"+id;
			pages = [
				{
					name:"",
					icon:"",
					assets:[
						{name:"Icons", paths:[["sp/assets/enemy/m/", "png"], ["sp/assets/enemy/s/", "png"]], index:DataIdx.BOSS_GENERAL, icon:"../GBFML/assets/webp/icon/eicon.webp", open:allow_open},
						{name:"Raid Entry Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.BOSS_APPEAR, icon:"../GBFML/assets/webp/icon/appear.webp", open:allow_open},
						{name:"Sprite Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.BOSS_SPRITE, icon:"../GBFML/assets/webp/icon/spritesheet.webp"},
						{name:"Attack Effect Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.BOSS_HIT, icon:"../GBFML/assets/webp/icon/auto.webp"},
						{name:"Special Attack Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.BOSS_SP, icon:"../GBFML/assets/webp/icon/ca.webp"},
						{name:"AOE Special Attack Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.BOSS_SP_ALL, icon:"../GBFML/assets/webp/icon/ca.webp"}
					]
				}
			];
			break;
		}
		case GBFType.job:
		{
			include_link = true;
			extra_links = [["Animations for " + id, "../GBFAP/assets/webp/icon.webp", "../GBFAP/?id="+id]];
			last_id = id;
			pages = [
				{
					name:"Home",
					icon:"../GBFML/assets/webp/icon/home.webp",
					assets:[
						{type:1, paths:[["sp/assets/leader/my/", "png"]], index:DataIdx.JOB_DETAIL_ALT, home:true}
					]
				},
				{
					name:"High Definition",
					icon:"../GBFML/assets/webp/btn_plus.webp",
					assets:[
						{name:"Profile Room", paths:[["sp/assets/leader/profile/", "png"]], icon:"../GBFML/assets/webp/icon/home.webp", index:DataIdx.JOB_DETAIL_ALT, lazy:true},
						{type:2, name:"Skycompass", paths:[["assets/customizes/jobs/1138x1138/", ".png"]], icon:"../GBFML/assets/webp/icon/skycompass_alpha.webp", special_index:"skycompass_main_character", lazy:true}
					]
				},
				{
					name:"Arts",
					icon:"../GBFML/assets/webp/icon/journal.webp",
					assets:[
						{type:1, paths:[["sp/assets/leader/job_change/", "png"]], index:DataIdx.JOB_DETAIL_ALT},
						{type:1, paths:[["sp/assets/leader/jobtree/", "png"]], index:DataIdx.JOB_ID},
						{type:1, paths:[["sp/ui/icon/job/", "png"]], index:DataIdx.JOB_ID, small:true},
						{type:1, paths:[["sp/ui/icon/job_complete/", "png"]], index:DataIdx.JOB_ID, small:true}
					]
				},
				{
					name:"Texts",
					icon:"../GBFML/assets/webp/icon/text.webp",
					assets:[
						{type:1, paths:[["sp/ui/job_name_tree_l/", "png"], ["sp/ui/job_name/job_change/", "png"],["sp/ui/job_name/job_list/", "png"],["sp/assets/leader/job_name_ml/", "png"],["sp/assets/leader/job_name_pp/", "png"],["sp/event/common/teamraid/assets/skin_name/", "png"]], index:DataIdx.JOB_ID, hidden:true, lazy:false}
					]
				},
				{
					name:"Profile",
					icon:"../GBFML/assets/webp/icon/profile.webp",
					assets:[
						{type:1, paths:[["sp/assets/leader/pm/", "png"]], index:DataIdx.JOB_DETAIL_ALT, profile:true}
					]
				},
				{
					name:"Portraits",
					icon:"../GBFML/assets/webp/icon/portrait.webp",
					assets:[
						{type:1, paths:[["sp/assets/leader/m/", "jpg"], ["sp/assets/leader/sd/m/", "jpg"], ["sp/assets/leader/skin/", "png"]], index:DataIdx.JOB_ALT},
						{name:"Battle Portraits", paths:[["sp/assets/leader/raid_normal/", "jpg"],["sp/assets/leader/btn/", "png"],["sp/assets/leader/result_ml/", "jpg"]], icon:"../GBFML/assets/webp/icon/battle.webp", index:DataIdx.JOB_DETAIL_ALT},
						{name:"Various Big Portraits", paths:[["sp/assets/leader/zoom/", "png"], ["sp/assets/leader/p/", "png"], ["sp/assets/leader/jobon_z/", "png"], ["sp/assets/leader/coop/", "png"]], index:DataIdx.JOB_DETAIL_ALT, icon:"../GBFML/assets/webp/icon/big_portrait.webp"},
						{name:"Various Small Portraits", paths:[["sp/assets/leader/s/", "jpg"], ["sp/assets/leader/talk/", "png"], ["sp/assets/leader/quest/", "jpg"], ["sp/assets/leader/t/", "png"], ["sp/assets/leader/raid_log/", "png"], ["sp/event/common/teamraid/assets/sd_skin/", "jpg"], ["sp/event/common/teamraid/assets/selected_skin_thumbnail/", "png"], ["sp/event/common/teamraid/assets/skin_info_thumbnail/", "png"]], icon:"../GBFML/assets/webp/icon/portrait.webp", index:DataIdx.JOB_DETAIL_ALT},
						{name:"Other Portraits", paths:[["sp/assets/leader/jlon/", "png"], ["sp/assets/leader/jloff/", "png"], ["sp/assets/leader/zenith/", "png"], ["sp/assets/leader/master_level/", "png"]], index:DataIdx.JOB_DETAIL, icon:"../GBFML/assets/webp/icon/other_category.webp", lazy:false}
					]
				},
				{
					name:"Sprites",
					icon:"../GBFML/assets/webp/icon/sprite.webp",
					assets:[
						{name:"Sprites", paths:[["sp/assets/leader/sd/", "png"]], icon:"../GBFML/assets/webp/icon/sprite.webp", index:DataIdx.JOB_DETAIL_ALL},
						{name:"Sprite Sheets", paths:[["sp/cjs/", "png"]], icon:"../GBFML/assets/webp/icon/spritesheet.webp", index:DataIdx.JOB_SPRITE},
						{name:"Attack Effect Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.JOB_PHIT, icon:"../GBFML/assets/webp/icon/auto.webp"},
						{name:"Charge Attack Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.JOB_SP, icon:"../GBFML/assets/webp/icon/ca.webp"},
						{name:"AOE Skill Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.JOB_AB_ALL, icon:"../GBFML/assets/webp/icon/skill.webp"},
						{name:"Single Target Skill Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.JOB_AB, icon:"../GBFML/assets/webp/icon/skill.webp"},
						{name:"Home Page Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.JOB_MYPAGE, icon:"../GBFML/assets/webp/icon/home.webp"},
						{name:"Unlock Sheets", paths:[["sp/cjs/", "png"]], index:DataIdx.JOB_UNLOCK, icon:"../GBFML/assets/webp/icon/lock.webp"},
						{name:"Custom Skill Previews", paths:[["sp/assets/leader/sd_ability/", "png"]], special_index:"custom_class_skill", icon:"../GBFML/assets/webp/icon/custom.webp", hidden:true, lazy:false}
					]
				}
			];
			break;
		}
		case GBFType.free:
		case GBFType.story0:
		case GBFType.story1:
		{
			switch(type)
			{
				case GBFType.free: last_id = "fr" + id; break;
				case GBFType.story0: last_id = "m1" + id; break;
				case GBFType.story1: last_id = "m2" + id; break;
			}
			pages = [
				{
					name:"",
					icon:"",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.STORY_CONTENT}
					]
				}
			];
			break;
		}
		case GBFType.fate:
		{
			keeptab = true;
			last_id = "fa"+id;
			pages = [
				{
					name:"Base",
					icon:"../GBFML/assets/webp/icon/art.webp",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.FATE_CONTENT}
					]
				},
				{
					name:"Uncap",
					icon:"../GBFML/assets/webp/icon/uncap.webp",
					assets:[
						{type:1, name:"Uncap Arts", paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.FATE_UNCAP_CONTENT}
					]
				},
				{
					name:"Transcendence",
					icon:"../GBFML/assets/webp/icon/transcendence.webp",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.FATE_TRANSCENDENCE_CONTENT}
					]
				},
				{
					name:"Others",
					icon:"../GBFML/assets/webp/icon/party.webp",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.FATE_OTHER_CONTENT}
					]
				}
			];
			break;
		}
		case GBFType.event:
		{
			keeptab = true;
			last_id = "q"+id;
			pages = [
				{
					name:"Arts",
					icon:"../GBFML/assets/webp/icon/art.webp",
					assets:[
						{type:6, paths:[["sp/archive/assets/island_m2/", ".png"], ["sp/archive/assets/island_m3/", ".png"]], lazy:false},
						{type:7, paths:[["sp/sidestory/assets/story_banner/story_", ".png"], ["sp/sidestory/assets/pop_image/story_", ".png"], ["sp/sidestory/story", "/assets/header/bg_header.jpg"]], lazy:false},
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.EVENT_INT, lazy:false},
					]
				},
				{
					name:"Opening",
					icon:"../GBFML/assets/webp/icon/scene_op.webp",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.EVENT_OP, lazy:false}
					]
				}
			];
			for(let i = 0; i < DataIdx.EVENT_MAX_CHAPTER; ++i)
			{
				pages.push({
					name:"Chapter " + (i+1),
					icon:"../GBFML/assets/webp/icon/scene_" + ("" + (i + 1)).padStart(2, "0") + ".webp",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.EVENT_CHAPTER_START + i}
					]
				});
			}
			pages = pages.concat([
				{
					name:"Ending",
					icon:"../GBFML/assets/webp/icon/scene_end.webp",
					assets:[
						{type:1, paths:[["sp/quest/scene/character/body/", "png"]], index:DataIdx.EVENT_ED}
					]
				},
				{
					name:"Skycompass",
					icon:"../GBFML/assets/webp/icon/skycompass_alpha.webp",
					assets:[
						{type:2, paths:[["assets/archives/events/"+data[DataIdx.EVENT_THUMB]+"/image/", "_free.png"]], index:DataIdx.EVENT_SKY}
					]
				},
			]);
			break;
		}
		case GBFType.skill:
		{
			last_id = "sk"+id;
			pages = [
				{
					name:"",
					icon:"",
					assets:[
						{type:1, paths:[["sp/ui/icon/ability/m/", "png"]], special_index:"use_files", small:true, hidden:true, lazy:false}
					]
				}
			];
			files = [""+parseInt(id), ""+parseInt(id)+"_1", ""+parseInt(id)+"_2", ""+parseInt(id)+"_3", ""+parseInt(id)+"_4", ""+parseInt(id)+"_5"];
			break;
		}
		case GBFType.buff:
		{
			last_id = "b"+id;
			pages = [
				{
					name:"",
					icon:"",
					assets:[
						{type:1, paths:[["sp/ui/icon/status/x64/status_"+data[0], "png"]], index:1, small:true}
					]
				}
			];
			break;
		}
		default:
		{
			console.error("Unknown type " + type);
			return;
		}
	}
	// quit if already loaded
	if(id == tmp_last_id && last_type == type)
	{
		open_tab("view");
		output.scrollIntoView();
		return;
	}
	// clean preview parts
	try
	{
		let preview = document.getElementById("preview");
		preview.innerHTML = "";
		add_to(preview, "button", {
			cls:["fullscreen-button"],
			onclick: function() {
				document.getElementById("preview").style.display = "none";
			},
			innertext: "Close"
		});
	} catch (err) {
		console.error("Exception", err);
	}
	// set last id and update query, etc...
	last_type = type;
	update_query(last_id);
	if(indexed)
	{
		update_history(id, type);
		init_bookmark_button(true, id, type);
	}
	// cleanup output and create fragment
	let fragment = document.createDocumentFragment();
	// open tab
	document.getElementById("tab-view").style.display = null;
	open_tab("view");
	// create header
	build_header(
		fragment,
		{
			id:id,
			target:target,
			data:data,
			navigation:indexed,
			navigation_special_targets:["free", "story0", "story1", "fate", "events"],
			lookup:indexed,
			related:indexed,
			link:include_link,
			extra_links:extra_links
		}
	);
	// tabs
	const tab_containers = [];
	for(const page of pages)
	{
		const tag_id = "asset-" + page.name.toLowerCase().replaceAll(" ", "-");
		let i = tab_containers.length;
		tab_containers.push([null, null]);
		// button
		tab_containers[i][0] = add_to(null, "button", {
			cls:["tab-button", "tab-asset-button"],
			id:"tab-" + tag_id,
			onclick:function() {
				open_asset_tab(tag_id)
			}
		});
		add_to(tab_containers[i][0], "img", {
			cls:["tab-button-icon"]
		}).src = page.icon;
		tab_containers[i][0].appendChild(document.createTextNode(page.name));
		// tab content
		tab_containers[i][1] = add_to(null, "div", {
			cls:["container", "tab-asset-content"],
			id:tag_id
		});
		tab_containers[i][1].style.display = "none";
		tab_containers[i][1].element_counter = 0;
		// add assets
		for(let j = 0; j < page.assets.length; ++j)
		{
			switch(page.assets[j].type ?? 0)
			{
				case 7: // event side story
				{
					if(!indexed || data[DataIdx.EVENT_SIDE] == null)
					{
						continue;
					}
					files = [data[DataIdx.EVENT_SIDE]];
					add_assets(tab_containers[i][1], id, page.assets[j], files);
					break;
				}
				case 6: // event thumbnail
				{
					if(!indexed || data[DataIdx.EVENT_THUMB] == null)
					{
						continue;
					}
					files = [data[DataIdx.EVENT_THUMB]];
					add_assets(tab_containers[i][1], id, page.assets[j], files);
					break;
				}
				case 5: // audios
				{
					if(!indexed)
					{
						continue;
					}
					files = get_file_list(id, data, page.assets[j], files, melee);
					add_audio_assets(tab_containers[i][1], id, files);
					break;
				}
				case 4: // scenes with details
				{
					files = get_file_list(id, data, page.assets[j], files, melee);
					const [section, div] = create_section(page.assets[j]);
					if(add_scene_assets(div, id, page.assets[j], files))
					{
						tab_containers[i][1].appendChild(section);
						tab_containers[i][1].element_counter++;
					}
					break;
				}
				case 3: // scenes
				{
					files = get_file_list(id, data, page.assets[j], files, melee);
					add_scene_assets(tab_containers[i][1], id, page.assets[j], files);
					break;
				}
				case 2: // skycompass
				{
					if((page.assets[j].name ?? null) != null)
					{
						files = get_file_list(id, data, page.assets[j], files, melee);
						const [section, div] = create_section(page.assets[j]);
						add_skycompass_assets(div, id, page.assets[j], files);
						tab_containers[i][1].appendChild(section);
						tab_containers[i][1].element_counter++;
					}
					else
					{
						files = get_file_list(id, data, page.assets[j], files, melee);
						add_skycompass_assets(tab_containers[i][1], id, page.assets[j], files);
					}
					break;
				}
				case 1: // no detail element
				{
					files = get_file_list(id, data, page.assets[j], files, melee);
					add_assets(tab_containers[i][1], id, page.assets[j], files);
					break;
				}
				default:
				{
					files = get_file_list(id, data, page.assets[j], files, melee);
					const [section, div] = create_section(page.assets[j]);
					if(add_assets(div, id, page.assets[j], files))
					{
						tab_containers[i][1].appendChild(section);
						tab_containers[i][1].element_counter++;
					}
					break;
				}
			}
		}
	}
	// clean empty tabs
	for(let i = 0; i < tab_containers.length;)
	{
		if(tab_containers[i][1].element_counter == 0)
		{
			tab_containers.splice(i, 1);
		}
		else
		{
			++i;
		}
	}
	// add tabs
	switch(tab_containers.length)
	{
		case 0:
		{
			output.innerHTML = '<img src="../GBFML/assets/webp/sorry.webp"><br>No assets available';
			return;
		}
		case 1:
		{
			if(keeptab) // still add the tab
			{
				fragment.appendChild(tab_containers[0][0]);
				tab_containers[0][0].classList.toggle("active", true);
			}
			fragment.appendChild(tab_containers[0][1]);
			tab_containers[0][1].style.display = "";
			break;
		}
		default:
		{
			for(const tab of tab_containers)
			{
				fragment.appendChild(tab[0]);
			}
			for(const tab of tab_containers)
			{
				fragment.appendChild(tab[1]);
			}
			// make first tab active and visible
			tab_containers[0][0].classList.toggle("active", true);
			tab_containers[0][1].style.display = "";
			break;
		}
	}
	// add close button to bottom of preview
	try
	{
		let preview = document.getElementById("preview");
		add_to(preview, "button", {
			cls:["fullscreen-button"],
			onclick: function() {
				document.getElementById("preview").style.display = "none";
			},
			innertext: "Close"
		});
	} catch (err) {
		console.error("Exception", err);
	}
	interrupt_image_downloads(output);
	// append fragment to output
	update_next_frame(function() {
		output.innerHTML = "";
		output.appendChild(fragment);
		output.scrollIntoView();
	});
}

function get_file_list(id, data, asset, files, melee)
{
	// special exceptions
	switch(asset.special_index ?? "")
	{
		case "use_files": // for npc / skills
		{
			files = files;
			break;
		}
		case "character_popup": // for chara popup portraits
		{
			files = [id, id+"_001"];
			break;
		}
		case "weapon_forge_header": // for weapon forge headers
		{
			files = [
				"job/header/"+id+".png",
				"number/header/"+id+".png",
				"seraphic/header/"+id+".png",
				"xeno/header/"+id+".png",
				"bahamut/header/"+id+".png",
				"omega/header/"+id+".png",
				"draconic/header/"+id+".png",
				"revans/header/"+id+".png"
			];
			break;
		}
		case "weapon_forge_portrait": // for weapon forge portraits
		{
			files = [
				"job/result/"+id+".png",
				"number/result/"+id+".png",
				"seraphic/result/"+id+".png",
				"xeno/result/"+id+".png",
				"bahamut/result/"+id+".png",
				"omega/result/"+id+".png",
				"draconic/result/"+id+".png",
				"revans/result/"+id+".png"
			];
			break;
		}
		case "custom_class_skill": // custom MC skin skills
		{
			files = [
				id+"_0_ability",
				id+"_1_ability",
				id+"_0_attack",
				id+"_1_attack"
			];
			for(let i = 1; i < 5; ++i)
				for(let j = 0; j < 2; ++j)
					files.push(id+"_"+j+"_vs_motion_"+i);
			break;
		}
		case "custom_outfit_skill": // custom character skin skills
		{
			files = [id+"_01_attack"];
			for(let i = 1; i < 5; ++i)
				files.push(id+"_01_vs_motion_"+i);
			break;
		}
		case "quest_portrait": // custom summon quest portraits
		{
			files = [
				id,
				id+"_hard",
				id+"_hard_plus",
				id+"_ex",
				id+"_ex_plus",
				id+"_high",
				id+"_high_plus"
			]; 
			break;
		}
		case "gacha_join": // gacha animation joincutin
		{
			if(id.startsWith("304") && parseInt(id) >= 3040630000) // bhaisa
			{
				files = [
					id+"/"+id+"_closeup_1",
					id+"/"+id+"_closeup_2",
					id+"/"+id+"_closeup_3",
					id+"/"+id+"_text_1"
				];
			}
			else
				files = [];
			break;
		}
		case "reward": // character fate episode rewards & chara weapon siero training reward
		{
			files = [id]; 
			break;
		}
		case "character_unlock": // character unlock
		{
			files = [
				id + "_char",
				id + "_char_w"
			]; 
			break;
		}
		case "recruit_header": // gacha cover
		{
			files = [
				id+"_1",
				id+"_3"
			];
			break;
		}
		case "news_art": // character news art
		{
			files = [id];
			break;
		}
		case "sprite": // weapon sprites
		{
			files = [];
			for(const entry of data[DataIdx.WEAP_GENERAL])
			{
				if(melee) // exception for melee weapon sprites
				{
					files.push(entry + "_1");
					files.push(entry + "_2");
				}
				else
				{
					files.push(entry);
				}
			}
			break;
		}
		case "skycompass_base": // skycompass art for base id
		{
			files = [id];
			break;
		}
		case "skycompass_main_character": // skycompass art for main character
		{
			files = [
				id+"_0",
				id+"_1"
			];
			break;
		}
		default:
		{
			files = data[asset.index];
		}
	}
	return files;
}

function add_assets(node, id, asset, files)
{
	if(typeof node.element_counter == "undefined")
	{
		node.element_counter = 0;
	}
	if(files.length == 0)
	{
		return false;
	}
	// for each path and file
	for(const path of asset.paths)
	{
		for(let i = 0; i < files.length; ++i)
		{
			add_image(node, id, files[i], asset, path);
		}
	}
	// add preview
	if((asset.home ?? false) || (asset.profile ?? false))
	{
		add_to(node, "br");
		add_to(node, "button", {
			cls:["fullscreen-button"],
			onclick: function() {
				document.getElementById("preview").style.display = "";
			},
			innertext:"Preview"
		})
	}
	return true;
}

// called if an asset doesn't download
function clean_asset(
	container,
	elem, 
	{
		html=null,
		clear_parent=true
	}={}
)
{
	if(typeof container.element_counter == "undefined")
	{
		throw new Error("Unexpected node passed to clean_asset()");
	}
	container.element_counter--;
	elem.remove();
	if(container.element_counter == 0)
	{
		// check for main tab
		if(typeof container.related_header != "undefined")
		{
			const tab_container = container.related_header.parentNode;
			if(clear_parent)
			{
				tab_container.element_counter--;
				if(tab_container.element_counter == 0)
				{
					tab_container.innerHTML = (
						'<img src="../GBFML/assets/webp/sorry.webp"><br><small>'
						+ (
							html
							? html
							: "Nothing is available."
						)
						+ "</small>"
					);
				}
				else
				{
					container.related_header.remove();
				}
			}
			else
			{
				tab_container.element_counter = -1; // force to negative to not cause a delete
				// force normal behavior
				container.innerHTML = (
					'<img src="../GBFML/assets/webp/sorry.webp"><br><small>'
					+ (
						html
						? html
						: "Nothing is available."
					)
					+ "</small>"
				);
			}
		}
		else
		{
			container.innerHTML = (
				'<img src="../GBFML/assets/webp/sorry.webp"><br>'
				+ (
					html
					? html
					: "Nothing is available."
				)
			);
		}
	}
}

function add_skycompass_assets(node, id, asset, files)
{
	if(typeof node.element_counter == "undefined")
	{
		node.element_counter = 0;
	}
	if(files.length == 0)
	{
		return false;
	}
	// go over paths and add the images
	for(const path of asset.paths)
	{
		for(let i = 0; i < files.length; ++i)
		{
			const file = files[i];
			if(file instanceof String && file.includes("_f"))
			{
				continue;
			}
			add_image(node, id, file, asset, path, true);
		}
	}
	return true;
}

function add_scene_assets(node, id, asset, suffixes)
{
	if("npc_replace" in index && id in index.npc_replace) // imported manual_npc_replace.json
		id = index.npc_replace[id]; // replace npc id
	let path = asset.bubble ? ["sp/raid/navi_face/", "png"] : ["sp/quest/scene/character/body/", "png"];
	let files = [];
	// prepare file list with id
	for(let i = 0; i < suffixes.length; ++i)
	{
		if(asset.bubble)
		{
			let add = true;
			for(const bf of no_speech_bubble_filter)
			{
				if(suffixes[i].includes(bf))
				{
					add = false;
					break;
				}
			}
			if(add)
				files.push(id + suffixes[i]);
		}
		else files.push(id + suffixes[i]);
	}
	let clone = {...asset};
	clone.paths = [path];
	return add_assets(node, id, clone, files);
}

// add the section header and container to put assets under
function create_section(asset)
{
	const div = add_to(
		null,
		"div",
		{
			cls:["asset-section"]
		}
	);
	// toggle button
	const btn = add_to(
		div,
		"button",
		{
			cls:["asset-section-button"],
			innertext:"+"
		}
	);
	// text
	const header = add_to(
		div,
		"div",
		{
			cls:["asset-section-header"]
		}
	);
	// add icon
	const icon = asset.icon ?? null;
	if(icon != null && icon != "")
	{
		add_to(header, "img", {
			cls:["result-icon"]
		}).src = icon;
	}
	// set text
	header.appendChild(document.createTextNode(asset.name));
	// prepare container
	const container = add_to(
		null,
		"div",
		{
			cls:["container"]
		}
	);
	div.asset_container = container;
	div.asset_container.related_header = div;
	// toggle logic
	btn.onclick = () => {
		if(btn.innerText == "+")
		{
			div.after(div.asset_container);
			btn.innerText = "-";
		}
		else
		{
			div.asset_container.remove();
			btn.innerText = "+";
		}
		beep();
	};
	return [div, div.asset_container];
}

// add an image asset
function add_image(node, id, file, asset, path, skycompass=false)
{
	if(typeof node.element_counter == "undefined")
	{
		node.element_counter = 0;
	}
	// form check
	if(!(asset.form ?? true) && (file.endsWith('_f') || file.endsWith('_f1')))
	{
		return;
	}
	// add link
	let ref = add_to(node, "a", {
		cls:["asset-link"]
	});
	ref.target = "_blank";
	ref.rel = "noopener noreferrer";
	// add image
	let img = add_to(ref, "img", {
		cls:["loading", ((asset.small ?? false) ? "asset-small" : "asset")]
	});
	img.referrerPolicy = "no-referrer";
	// set path
	if(skycompass)
	{
		img.src = gbf.skycompass_endpoint() + path[0] + file + path[1];
	}
	else if(file.endsWith(".png") || file.endsWith(".jpg")) // if extension is already set
	{
		img.src = gbf.endpoint() + "assets_en/img_low/" + path[0] + file;
	}
	else if(path[1].endsWith(".png") || path[1].endsWith(".jpg"))
	{
		img.src = gbf.endpoint() + "assets_en/img_low/" + path[0] + file + path[1];
	}
	else
	{
		img.src = gbf.endpoint() + "assets_en/img_low/" + path[0] + file + "." + path[1];
	}
	// set link to img src but with lower quality
	ref.setAttribute('href', img.src.replace("img_low", "img").replace("img_mid", "img"));
	// set lazy loading
	if(asset.lazy ?? true)
	{
		img.loading = "lazy";
	}
	// set hidden
	if((asset.hidden ?? false) && !(asset.lazy ?? true)) // make it uncompatible with lazy loading
	{
		ref.style.display = "none";
	}
	// set events
	img.onerror = () => {
		if(skycompass)
		{
			clean_asset(
				node,
				img,
				{
					html:"Sorry, nothing is available.<br/>Note: Collaborations don't have Sky Compass arts.",
					clear_parent:false
				}
			);
		}
		else
		{
			switch(asset.name)
			{
				case "Profile Room":
				{
					clean_asset(
						node,
						ref,
						{
							html:"Sorry, nothing is available.<br/>Note: Collaborations don't have Profile Room arts.",
							clear_parent:false
						}
					);
					break;
				}
				default:
				{
					clean_asset(
						node,
						ref
					);
					break;
				}
			}
		}
	};
	img.onload = () => {
		img.classList.toggle("loading", false);
		img.classList.toggle("asset-skycompass", skycompass);
		img.onload = null;
		ref.style.display = "";
		// make text visible
		if(img.text_node)
		{
			img.text_node.style.display = "";
		}
	};
	// add filename
	const txt = add_to(ref, "div", {
		cls:["asset-text", ((asset.small ?? false) ? "asset-text-small" : "asset-text-big")],
		innertext: img.src.split("/").pop().replaceAll("_", " ").trim()
	});
	txt.classList.toggle("asset-text-sky", skycompass);
	txt.style.display = "none";
	img.text_node = txt;
	// increase counter
	node.element_counter++;
	// for mypage and profile previews
	try
	{
		// add the fulle preview in the dedicated part
		if(asset.home ?? false)
		{
			let previewref = add_to(document.getElementById("preview"), "div", {
				cls:["preview-mypage-top"]
			});
			add_to(previewref, "img", {
				cls:["preview-mypage-bg"],
				onerror: function() {
					this.parentNode.remove();
				}
			}).src = ref.href;
		}
		if(asset.profile ?? false)
		{
			let previewref = add_to(document.getElementById("preview"), "div", {
				cls:["preview-profile-top"]
			});
			add_to(previewref, "img", {
				cls:["preview-profile-bg"],
				onerror: function() {
					this.parentNode.remove();
				}
			}).src = ref.href;
		}
	} catch(err) {
		console.error("Exception in add_image", err);
	}
}

function add_audio_assets(node, id, sounds)
{
	if(typeof node.element_counter == "undefined")
	{
		node.element_counter = 0;
	}
	const GENERIC_AUDIO = "Audios";
	let sorted_sound = {"Audios":[]};
	let checks = {
		"": GENERIC_AUDIO,
		"_boss_v_": "Boss",
		"_v_": "Audio lines",
		"mypage": "My Page",
		"birthday": "Happy Birthday",
		"year": "Happy New Year",
		"alentine": "Valentine",
		"hite": "White Day",
		"alloween": "Halloween",
		"mas": "Christmas",
		"introduce": "Recruit",
		"formation": "Add to Party",
		"evolution": "Evolution",
		"zenith_": "Extended Mastery",
		"archive": "Journal",
		"cutin": "Battle",
		"attack": "Attack",
		"kill": "Enemy Defeated",
		"ability_them": "Offensive Skill",
		"ability_us": "Buff Skill",
		"ready": "CA Ready",
		"mortal": "Charge Attack",
		"chain": "Chain Burst Banter",
		"damage": "Damaged",
		"healed": "Healed",
		"hp_down": "HP Down",
		"power_down": "Debuffed",
		"dying": "Dying",
		"lose": "K.O.",
		"win": "Win",
		"player": "To Player",
		"pair": "Banter"
	};
	// fix for 2014-2015 mess
	const is_old_my_page = new Set([
		"_birthday1", "_Birthday1",
		"_newyear1", "_Newyear1",
		"_valentine1", "_Valentine1",
		"_whiteday1", "_Whiteday1", "_WhiteDay1",
		"_halloween1", "_Halloween1",
		"_christmas1", "_Christmas1",
		"_xmas1", "_Xmas1",
		"_birthday2", "_Birthday2",
		"_newyear2", "_Newyear2",
		"_valentine2", "_Valentine2",
		"_whiteday2", "_Whiteday2", "_WhiteDay2",
		"_halloween2", "_Halloween2",
		"_christmas2", "_Christmas2",
		"_xmas2", "_Xmas2",
	]);
	// sort sounds
	for(let sound of sounds)
	{
		// exception for my page lines
		if(
			sound.includes("_mypage")
			|| is_old_my_page.has(sound)
		)
		{
			if(!("My Page" in sorted_sound))
			{
				sorted_sound["My Page"] = [];
			}
			sorted_sound["My Page"].push(sound);
			continue;
		}
		let found = false;
		for(const [k, v] of Object.entries(checks))
		{
			if(found || k == "")
			{
				continue;
			}
			if(sound.includes(k))
			{
				found = true;
				if(!(v in sorted_sound))
				{
					sorted_sound[v] = [];
				}
				sorted_sound[v].push(sound);
				break;
			}
		}
		if(!found)
		{
			sorted_sound[GENERIC_AUDIO].push(sound);
		}
	}
	// remove generic category if empty
	if(sorted_sound[GENERIC_AUDIO].length == 0)
		delete sorted_sound[GENERIC_AUDIO];
	// sort content
	for(const [k, v] of Object.entries(checks))
	{
		if(v in sorted_sound && sorted_sound[v].length > 0)
		{
			sorted_sound[v].sort(
				(a, b) => {
					const uncap_suffix = ["02", "03", "04", "05"];
					const a_has_uncap = uncap_suffix.includes(a.split("_")[1]);
					const b_has_uncap = uncap_suffix.includes(b.split("_")[1]);
					if(a_has_uncap && !b_has_uncap)
					{
						return 1;
					}
					else if(!a_has_uncap && b_has_uncap)
					{
						return -1;
					}
					// normal sorting
					return a.localeCompare(
						b,
						undefined,
						{
							numeric: true,
							sensitivity: 'base'
						}
					);
				}
			);
		}
		else if(v in sorted_sound)
		{
			delete sorted_sound[v];
		}
	}
	// sort categories
	sorted_sound = Object.keys(sorted_sound).sort().reduce(
		(obj, key) => {
			obj[key] = sorted_sound[key]; 
			return obj;
		}, 
		{}
	);
	// check if there is at least one sound
	if(Object.keys(sorted_sound).length == 0)
	{
		return false;
	}
	else
	{
		// add audio player
		audio = new AudioVoicePlayer(node, id, sorted_sound);
		node.element_counter++;
		return true;
	}
}

// random button
function random_lookup()
{
	if(typeof gbf == "undefined")
	{
		return;
	}
	const targets = ["characters", "partners", "summons", "weapons", "shields", "manaturas", "enemies", "skins", "job", "npcs", "events", "skills", "buffs", "story0", "story1", "fate"]; // limited to these caregories
	let total = 0;
	let keys = {}
	// count how many elements
	for(let e of targets)
	{
		keys[e] = Object.keys(index[e]);
		total += keys[e].length;
	}
	if(!isNaN(total) && total > 0)
	{
		let roll = Math.floor(Math.random() * total); // roll dice between 0 and total (excluded)
		for(let e of targets) // loop over targets again
		{
			if(roll >= keys[e].length) // if we're outside bounds of current category
			{
				roll -= keys[e].length; // remove excess
			}
			else
			{
				// lookup at selected position
				// (prepend id prefix)
				lookup(
					gbf.get_prefix(gbf.index_to_type(e))
					+ keys[e][roll],
					false
				);
			}
		}
	}
}

// build header callback
function get_special_navigation_indexes(id, target, key_index, keys)
{
	const next = search_next_element(target, keys, key_index, 1);
	const previous = search_next_element(target, keys, key_index, -1);
	return [previous, next];
}

function search_next_element(target, keys, start, step)
{
	let i = start;
	while(true)
	{
		i = (i + step + keys.length) % keys.length;
		if(i == start)
		{
			return start;
		}
		else if(index[target][keys[i]] !== 0)
		{
			if(
				(
					target == "events"
					&& (
						index[target][keys[i]][DataIdx.EVENT_THUMB] != null
						|| index[target][keys[i]][DataIdx.EVENT_SIDE] != null
					)
				)
				|| validate_index_has_content(index[target][keys[i]])
			)
			{
				break;
			}
		}
	}
	return i;
}

function validate_index_has_content(data)
{
	for(let i = 0; i < data.length; ++i)
	{
		if(data[i] != null && typeof data[i] === "object")
		{
			if(data[i].length > 0)
			{
				return true;
			}
		}
	}
	return false;
}