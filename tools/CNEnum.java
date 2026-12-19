package nomanssave;

import java.util.HashMap;

/**
 * 枚举显示名汉化表。
 *
 * <p>只影响 {@code toString()}（界面显示），不影响 {@code name()}（存档读写）。
 * 修改器里枚举下拉框的渲染走 toString()，而读写存档走 name()
 * （见 cO.c(Object)：Enum 分支显式调 name()），两条路径天然分离，
 * 所以在这里做映射不会破坏存档。</p>
 *
 * <p>本表只用于「没有独立显示名字段」或「显示名字段被非显示路径依赖」的枚举：
 * 普通自带显示名字段的枚举（gs/ex/gL/gx/gy/gq/eU/go），直接改那个字段即可。
 * 例外是护卫舰类型 gr：它的显示名字段 name 被 gr.an() 用来解析存档与 frigates.xml 的
 * primary/secondary，字段必须保持英文，只能靠覆写 toString() 显示中文
 * （写回存档处已改调 gr.rawName() 取英文字段）。</p>
 */
public final class CNEnum {

    private CNEnum() {
    }

    /** 生物群系（gi）—— 对应官方 UI_PET_CLIMATE_* 词条 */
    private static final HashMap<String, String> GI = new HashMap<String, String>();
    /** 生物属种（gk）—— 游戏内无对应官方词条，按通用译名 */
    private static final HashMap<String, String> GK = new HashMap<String, String>();
    /** 种族（gd）：常量名是存档标识符，必须保持 Traders/Warriors/Explorers */
    private static final HashMap<String, String> GD = new HashMap<String, String>();
    /** 殖民地属性（gG）*/
    private static final HashMap<String, String> GG = new HashMap<String, String>();
    /** 同伴登记簿条目（gl）*/
    private static final HashMap<String, String> GL = new HashMap<String, String>();
    /** 游戏模式（fn）*/
    private static final HashMap<String, String> FN = new HashMap<String, String>();
    /** 护卫舰类型（gr）：字段 name 兼作解析键，必须保留英文，只覆写 toString() */
    private static final HashMap<String, String> GR = new HashMap<String, String>();

    static {
        GI.put("Lush", "草木茂盛");
        GI.put("Toxic", "有毒");
        GI.put("Scorched", "炽热");
        GI.put("Radioactive", "放射性");
        GI.put("Frozen", "冻结");
        GI.put("Barren", "贫瘠");
        GI.put("Dead", "缺乏空气");
        GI.put("Weird", "不寻常");
        GI.put("Red", "红色");
        GI.put("Green", "绿色");
        GI.put("Blue", "蓝色");
        GI.put("Test", "测试");
        GI.put("Swamp", "土本沼泽");
        GI.put("Lava", "遍布火山");
        GI.put("Waterworld", "水栖");
        GI.put("All", "所有");

        GK.put("None", "无");
        GK.put("Bird", "鸟类");
        GK.put("FlyingLizard", "飞行蜥蜴");
        GK.put("FlyingSnake", "飞蛇");
        GK.put("Butterfly", "蝴蝶");
        GK.put("FlyingBeetle", "飞行甲虫");
        GK.put("Beetle", "甲壳虫");
        GK.put("Fish", "鱼类");
        GK.put("Shark", "鲨鱼");
        GK.put("Crab", "螃蟹");
        GK.put("Snake", "蛇类");
        GK.put("Dino", "恐龙");
        GK.put("Antelope", "羚羊");
        GK.put("Rodent", "啮齿动物");
        GK.put("Cat", "猫科");
        GK.put("Fiend", "恶魔");
        GK.put("Drone", "无人机");
        GK.put("Quad", "四足机甲");
        GK.put("SpiderQuad", "蛛形四足机甲");
        GK.put("SpiderQuadMini", "小型蛛形四足机甲");
        GK.put("Walker", "步行机甲");
        GK.put("Predator", "捕食者");
        GK.put("PlayerPredator", "拟人捕食者");
        GK.put("Prey", "猎物");
        GK.put("Passive", "被动");
        GK.put("FishPredator", "捕食性鱼类");
        GK.put("FishPrey", "食用鱼类");
        GK.put("FiendFishSmall", "小型恶魔鱼");
        GK.put("FiendFishBig", "大型恶魔鱼");
        GK.put("Jellyfish", "水母");
        GK.put("LandJellyfish", "陆生水母");
        GK.put("RockCreature", "岩石生物");
        GK.put("MiniFiend", "小型恶魔");
        GK.put("Floater", "浮游体");
        GK.put("Scuttler", "疾行虫");
        GK.put("Slug", "蛞蝓");
        GK.put("MiniDrone", "小型无人机");
        GK.put("MiniRobo", "小型机器人");
        GK.put("SpaceFloater", "太空浮游体");
        GK.put("Weird", "奇异生物");
        GK.put("SeaSnake", "海蛇");
        GK.put("SandWorm", "沙虫");
        GK.put("ProtoRoller", "原初滚兽");
        GK.put("ProtoFlyer", "原初飞兽");
        GK.put("ProtoDigger", "原初掘兽");
        GK.put("Plough", "犁兽");
        GK.put("Digger", "挖掘者");
        GK.put("Drill", "钻头");
        GK.put("Brainless", "无脑生物");
        GK.put("Pet", "宠物");

        GD.put("Traders", "商人");
        GD.put("Warriors", "战士");
        GD.put("Explorers", "探险家");

        GG.put("Population", "人口");
        GG.put("Happiness", "幸福度");
        GG.put("Production", "生产");
        GG.put("Upkeep", "维护费");
        GG.put("Sentinels", "哨兵");
        GG.put("Debt", "债务");
        GG.put("Alert", "警戒");

        GL.put("Pet", "宠物");
        GL.put("Egg", "卵");

        FN.put("NORMAL", "普通");
        FN.put("SURVIVAL", "生存");
        FN.put("CREATIVE", "创造");
        FN.put("AMBIENT", "漫游");
        FN.put("PERMADEATH", "永久死亡");
        FN.put("EXPEDITION", "远征");
        FN.put("RELAXED", "休闲");
        FN.put("CUSTOM", "自定义");

        GR.put("COMBAT", "战斗");
        GR.put("EXPLORATION", "探索");
        GR.put("MINING", "采矿");
        GR.put("DIPLOMACY", "外交");
        GR.put("SUPPORT", "支援");
        GR.put("NORMANDY", "诺曼底");
        GR.put("DEEPSPACE", "深空");
        GR.put("DEEPSPACECOMMON", "普通深空");
        GR.put("PIRATE", "海盗");
        GR.put("GHOSTSHIP", "幽灵船");
    }

    private static String tr(HashMap<String, String> m, String n) {
        if (n == null) {
            return null;
        }
        String s = m.get(n);
        return s == null ? n : s;   // 无映射时原样返回：宁可显示英文，也不要变空白
    }

    public static String trGi(String n) { return tr(GI, n); }
    public static String trGk(String n) { return tr(GK, n); }
    public static String trGd(String n) { return tr(GD, n); }
    public static String trGg(String n) { return tr(GG, n); }
    public static String trGl(String n) { return tr(GL, n); }
    public static String trFn(String n) { return tr(FN, n); }
    public static String trGr(String n) { return tr(GR, n); }
}
