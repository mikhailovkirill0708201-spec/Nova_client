#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_mod.py — создаёт проект NovaClient для Minecraft 1.21.4 (Fabric).
Запуск: python generate_mod.py
"""

import os
from pathlib import Path

ROOT = Path.cwd() / "NovaClient"

FILES = {}

# ------------------------------------------------------------------
# Gradle
# ------------------------------------------------------------------
FILES["settings.gradle"] = """\
pluginManagement {
    repositories {
        maven {
            name = 'Fabric'
            url = 'https://maven.fabricmc.net/'
        }
        mavenCentral()
        gradlePluginPortal()
    }
}

rootProject.name = 'novaclient'
"""

FILES["gradle.properties"] = """\
# Fabric Properties
minecraft_version=1.21.4
yarn_mappings=1.21.4+build.8
loader_version=0.16.10
fabric_version=0.115.0+1.21.4
loom_version=1.9-SNAPSHOT

# Mod Properties
mod_version=1.0.0
maven_group=com.novaclient
archives_base_name=novaclient

# Java
org.gradle.jvmargs=-Xmx2G
org.gradle.parallel=true
"""

FILES["build.gradle"] = """\
plugins {
    id 'fabric-loom' version "${loom_version}"
    id 'maven-publish'
}

version = project.mod_version
group = project.maven_group

base {
    archivesName = project.archives_base_name
}

repositories {
    maven { url 'https://maven.fabricmc.net/' }
    mavenCentral()
}

dependencies {
    minecraft "com.mojang:minecraft:${project.minecraft_version}"
    mappings "net.fabricmc:yarn:${project.yarn_mappings}:v2"
    modImplementation "net.fabricmc:fabric-loader:${project.loader_version}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:${project.fabric_version}"
}

processResources {
    inputs.property "version", project.version
    filesMatching("fabric.mod.json") {
        expand "version": project.version
    }
}

tasks.withType(JavaCompile).configureEach {
    it.options.release = 21
}

java {
    withSourcesJar()
    sourceCompatibility = JavaVersion.VERSION_21
    targetCompatibility = JavaVersion.VERSION_21
}

jar {
    from("LICENSE") {
        rename { "${it}_${project.base.archivesName.get()}" }
    }
}
"""

# ------------------------------------------------------------------
# Resources
# ------------------------------------------------------------------
FILES["src/main/resources/fabric.mod.json"] = """\
{
  "schemaVersion": 1,
  "id": "novaclient",
  "version": "${version}",
  "name": "NovaClient",
  "description": "A client-side utility mod for Minecraft 1.21.4.",
  "authors": ["Nova"],
  "contact": {},
  "license": "MIT",
  "environment": "client",
  "entrypoints": {
    "client": [
      "com.novaclient.NovaClient"
    ]
  },
  "mixins": [
    "novaclient.mixins.json"
  ],
  "depends": {
    "fabricloader": ">=0.16.10",
    "minecraft": "~1.21.4",
    "java": ">=21",
    "fabric-api": ">=0.115.0"
  }
}
"""

FILES["src/main/resources/novaclient.mixins.json"] = """\
{
  "required": true,
  "package": "com.novaclient.mixin",
  "compatibilityLevel": "JAVA_21",
  "client": [],
  "injectors": {
    "defaultRequire": 1
  }
}
"""

# ------------------------------------------------------------------
# Java: main entry
# ------------------------------------------------------------------
FILES["src/main/java/com/novaclient/NovaClient.java"] = """\
package com.novaclient;

import com.novaclient.gui.ClickGUI;
import com.novaclient.module.ModuleManager;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

public class NovaClient implements ClientModInitializer {
    public static final String MOD_ID = "novaclient";
    public static ModuleManager moduleManager = new ModuleManager();
    public static KeyBinding guiKey;

    @Override
    public void onInitializeClient() {
        moduleManager.init();

        guiKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.novaclient.gui",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_K,
                "category.novaclient"
        ));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (guiKey.wasPressed()) {
                client.setScreen(new ClickGUI());
            }
            moduleManager.onTick();
        });
    }
}
"""

# ------------------------------------------------------------------
# Java: Module base + manager + settings
# ------------------------------------------------------------------
FILES["src/main/java/com/novaclient/module/Category.java"] = """\
package com.novaclient.module;

public enum Category {
    COMBAT("Combat"),
    MOVEMENT("Movement"),
    RENDER("Render"),
    PLAYER("Player");

    public final String name;

    Category(String name) {
        this.name = name;
    }
}
"""

FILES["src/main/java/com/novaclient/module/settings/Setting.java"] = """\
package com.novaclient.module.settings;

public abstract class Setting<T> {
    public final String name;
    public T value;

    protected Setting(String name, T defaultValue) {
        this.name = name;
        this.value = defaultValue;
    }

    public abstract void toggle();
}
"""

FILES["src/main/java/com/novaclient/module/settings/BooleanSetting.java"] = """\
package com.novaclient.module.settings;

public class BooleanSetting extends Setting<Boolean> {
    public BooleanSetting(String name, boolean defaultValue) {
        super(name, defaultValue);
    }

    @Override
    public void toggle() {
        value = !value;
    }
}
"""

FILES["src/main/java/com/novaclient/module/Module.java"] = """\
package com.novaclient.module;

import com.novaclient.module.settings.Setting;
import net.minecraft.client.MinecraftClient;

import java.util.ArrayList;
import java.util.List;

public abstract class Module {
    public final String name;
    public final Category category;
    public boolean enabled = false;
    public int key = -1; // -1 = не назначена
    public final List<Setting<?>> settings = new ArrayList<>();

    protected Module(String name, Category category) {
        this.name = name;
        this.category = category;
    }

    public void toggle() {
        enabled = !enabled;
        if (enabled) onEnable();
        else onDisable();
    }

    public void onEnable() {}
    public void onDisable() {}
    public void onTick(MinecraftClient client) {}

    protected void addSetting(Setting<?> setting) {
        settings.add(setting);
    }
}
"""

FILES["src/main/java/com/novaclient/module/ModuleManager.java"] = """\
package com.novaclient.module;

import com.novaclient.module.modules.*;
import net.minecraft.client.MinecraftClient;

import java.util.ArrayList;
import java.util.List;

public class ModuleManager {
    public static final List<Module> MODULES = new ArrayList<>();

    public void init() {
        MODULES.add(new KillAura());
        MODULES.add(new Flight());
        MODULES.add(new Speed());
        MODULES.add(new Spider());
        MODULES.add(new AutoTotem());
        MODULES.add(new AutoEat());
        MODULES.add(new ArmorAlert());
        MODULES.add(new AutoDodge());
        MODULES.add(new BlockESP());
    }

    public void onTick() {
        MinecraftClient client = MinecraftClient.getInstance();
        for (Module module : MODULES) {
            if (module.enabled) {
                module.onTick(client);
            }
        }
    }

    public static List<Module> getByCategory(Category category) {
        List<Module> list = new ArrayList<>();
        for (Module m : MODULES) {
            if (m.category == category) list.add(m);
        }
        return list;
    }
}
"""

# ------------------------------------------------------------------
# Java: ClickGUI
# ------------------------------------------------------------------
FILES["src/main/java/com/novaclient/gui/ClickGUI.java"] = """\
package com.novaclient.gui;

import com.novaclient.NovaClient;
import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.ModuleManager;
import com.novaclient.module.settings.BooleanSetting;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.InputUtil;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class ClickGUI extends Screen {
    private Category selectedCategory = Category.COMBAT;
    private final Map<Module, Boolean> waitingKey = new HashMap<>();

    public ClickGUI() {
        super(Text.literal("NovaClient"));
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        this.renderBackground(context, mouseX, mouseY, delta);

        int x = 40;
        int y = 40;

        // Категории
        int catX = x;
        for (Category cat : Category.values()) {
            boolean hovered = mouseX >= catX && mouseX <= catX + 80 && mouseY >= y && mouseY <= y + 20;
            int color = cat == selectedCategory ? 0xFF00AAFF : (hovered ? 0xFF555555 : 0xFF333333);
            context.fill(catX, y, catX + 80, y + 20, color);
            context.drawText(this.textRenderer, cat.name, catX + 10, y + 6, 0xFFFFFFFF, false);
            catX += 85;
        }

        // Список модулей
        List<Module> modules = ModuleManager.getByCategory(selectedCategory);
        int modY = y + 40;
        for (Module module : modules) {
            int modX = x;
            boolean hovered = mouseX >= modX && mouseX <= modX + 200 && mouseY >= modY && mouseY <= modY + 18;
            int bg = module.enabled ? 0xFF006600 : (hovered ? 0xFF555555 : 0xFF222222);
            context.fill(modX, modY, modX + 200, modY + 18, bg);
            String keyName = module.key == -1 ? "NONE" : InputUtil.fromKeyCode(module.key, 0).getLocalizedText().getString();
            context.drawText(this.textRenderer, module.name + " [" + keyName + "]", modX + 4, modY + 4, 0xFFFFFFFF, false);
            modY += 22;
        }

        // Настройки BlockESP
        if (selectedCategory == Category.RENDER) {
            Module blockEsp = ModuleManager.MODULES.stream()
                    .filter(m -> m.name.equals("BlockESP"))
                    .findFirst().orElse(null);
            if (blockEsp != null && blockEsp.enabled) {
                int setY = modY + 20;
                for (var s : blockEsp.settings) {
                    if (s instanceof BooleanSetting bs) {
                        boolean hovered = mouseX >= x && mouseX <= x + 200 && mouseY >= setY && mouseY <= setY + 16;
                        int bg2 = bs.value ? 0xFF006600 : (hovered ? 0xFF555555 : 0xFF222222);
                        context.fill(x, setY, x + 200, setY + 16, bg2);
                        context.drawText(this.textRenderer, bs.name, x + 4, setY + 4, 0xFFFFFFFF, false);
                        setY += 20;
                    }
                }
            }
        }

        super.render(context, mouseX, mouseY, delta);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        int x = 40;
        int y = 40;

        // Клик по категориям
        int catX = x;
        for (Category cat : Category.values()) {
            if (mouseX >= catX && mouseX <= catX + 80 && mouseY >= y && mouseY <= y + 20) {
                selectedCategory = cat;
                return true;
            }
            catX += 85;
        }

        // Клик по модулям
        List<Module> modules = ModuleManager.getByCategory(selectedCategory);
        int modY = y + 40;
        for (Module module : modules) {
            if (mouseX >= x && mouseX <= x + 200 && mouseY >= modY && mouseY <= modY + 18) {
                if (button == 0) {
                    module.toggle();
                } else if (button == 1) {
                    waitingKey.put(module, true);
                }
                return true;
            }
            modY += 22;
        }

        // Клик по настройкам BlockESP
        if (selectedCategory == Category.RENDER) {
            Module blockEsp = ModuleManager.MODULES.stream()
                    .filter(m -> m.name.equals("BlockESP"))
                    .findFirst().orElse(null);
            if (blockEsp != null && blockEsp.enabled) {
                int setY = modY + 20;
                for (var s : blockEsp.settings) {
                    if (s instanceof BooleanSetting bs) {
                        if (mouseX >= x && mouseX <= x + 200 && mouseY >= setY && mouseY <= setY + 16) {
                            bs.toggle();
                            return true;
                        }
                        setY += 20;
                    }
                }
            }
        }

        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        for (Module module : waitingKey.keySet()) {
            module.key = keyCode;
            waitingKey.remove(module);
            return true;
        }
        if (keyCode == GLFW.GLFW_KEY_ESCAPE) {
            this.close();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
"""

# ------------------------------------------------------------------
# Java: Modules
# ------------------------------------------------------------------
FILES["src/main/java/com/novaclient/module/modules/KillAura.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Box;

public class KillAura extends Module {
    public KillAura() {
        super("KillAura", Category.COMBAT);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null || client.world == null || client.interactionManager == null) return;

        Box box = client.player.getBoundingBox().expand(4.2);
        Entity target = null;
        double bestDist = Double.MAX_VALUE;

        for (Entity e : client.world.getOtherEntities(client.player, box)) {
            if (e == client.player) continue;
            if (!(e instanceof HostileEntity || e instanceof PlayerEntity)) continue;
            if (e instanceof PlayerEntity p && p == client.player) continue;

            double dist = e.squaredDistanceTo(client.player);
            if (dist < bestDist) {
                bestDist = dist;
                target = e;
            }
        }

        if (target != null && client.player.getAttackCooldownProgress(0.5f) >= 1.0f) {
            client.interactionManager.attackEntity(client.player, target);
            client.player.swingHand(Hand.MAIN_HAND);
        }
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/Flight.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.util.math.Vec3d;

public class Flight extends Module {
    public Flight() {
        super("Flight", Category.MOVEMENT);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null) return;

        double speed = 0.3;
        Vec3d vel = client.player.getVelocity();

        double forward = 0;
        double strafe = 0;
        double up = 0;

        if (client.options.forwardKey.isPressed()) forward += 1;
        if (client.options.backKey.isPressed()) forward -= 1;
        if (client.options.leftKey.isPressed()) strafe += 1;
        if (client.options.rightKey.isPressed()) strafe -= 1;
        if (client.options.jumpKey.isPressed()) up += 1;
        if (client.options.sneakKey.isPressed()) up -= 1;

        double yaw = Math.toRadians(client.player.getYaw());
        double sin = Math.sin(yaw);
        double cos = Math.cos(yaw);

        double vx = (strafe * cos - forward * sin) * speed;
        double vz = (forward * cos + strafe * sin) * speed;
        double vy = up * speed;

        client.player.setVelocity(vx, vy, vz);
        client.player.fallDistance = 0;
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/Speed.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.settings.BooleanSetting;
import net.minecraft.client.MinecraftClient;

public class Speed extends Module {
    private final BooleanSetting sprintBoost = new BooleanSetting("Sprint boost", true);

    public Speed() {
        super("Speed", Category.MOVEMENT);
        addSetting(sprintBoost);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null) return;

        double speed = 0.12;
        if (client.player.isSprinting() && sprintBoost.value) {
            speed = 0.16;
        }

        if (client.options.forwardKey.isPressed() || client.options.backKey.isPressed()
                || client.options.leftKey.isPressed() || client.options.rightKey.isPressed()) {
            client.player.setVelocity(client.player.getVelocity().x * (1 + speed),
                    client.player.getVelocity().y,
                    client.player.getVelocity().z * (1 + speed));
        }
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/Spider.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;

public class Spider extends Module {
    public Spider() {
        super("Spider", Category.MOVEMENT);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null) return;
        if (client.player.horizontalCollision) {
            client.player.setVelocity(client.player.getVelocity().x, 0.2, client.player.getVelocity().z);
        }
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/AutoTotem.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.Items;
import net.minecraft.screen.slot.SlotActionType;

public class AutoTotem extends Module {
    public AutoTotem() {
        super("AutoTotem", Category.PLAYER);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null || client.interactionManager == null) return;

        if (client.player.getOffHandStack().getItem() == Items.TOTEM_OF_UNDYING) return;

        for (int i = 0; i < 36; i++) {
            if (client.player.getInventory().getStack(i).getItem() == Items.TOTEM_OF_UNDYING) {
                int slot = i < 9 ? i + 36 : i;
                client.interactionManager.clickSlot(
                        client.player.playerScreenHandler.syncId,
                        slot, 0, SlotActionType.PICKUP, client.player
                );
                client.interactionManager.clickSlot(
                        client.player.playerScreenHandler.syncId,
                        45, 0, SlotActionType.PICKUP, client.player
                );
                break;
            }
        }
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/AutoEat.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.component.DataComponentTypes;

public class AutoEat extends Module {
    public AutoEat() {
        super("AutoEat", Category.PLAYER);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null) return;

        if (client.player.getHungerManager().getFoodLevel() > 14) {
            client.options.useKey.setPressed(false);
            return;
        }

        for (int i = 0; i < 9; i++) {
            var stack = client.player.getInventory().getStack(i);
            if (!stack.isEmpty() && stack.contains(DataComponentTypes.FOOD)) {
                client.player.getInventory().selectedSlot = i;
                client.options.useKey.setPressed(true);
                return;
            }
        }
    }

    @Override
    public void onDisable() {
        MinecraftClient.getInstance().options.useKey.setPressed(false);
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/ArmorAlert.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;

public class ArmorAlert extends Module {
    public ArmorAlert() {
        super("ArmorAlert", Category.RENDER);
        HudRenderCallback.EVENT.register((context, tickCounter) -> {
            if (!enabled) return;
            MinecraftClient client = MinecraftClient.getInstance();
            if (client.player == null) return;

            boolean low = false;
            for (ItemStack stack : client.player.getArmorItems()) {
                if (stack.isEmpty()) continue;
                float durability = (stack.getMaxDamage() - stack.getDamage()) / (float) stack.getMaxDamage();
                if (durability < 0.2f) {
                    low = true;
                    break;
                }
            }

            if (low) {
                int width = client.getWindow().getScaledWidth();
                int height = client.getWindow().getScaledHeight();
                String msg = "LOW ARMOR!";
                int textWidth = client.textRenderer.getWidth(msg);
                context.drawText(client.textRenderer, Text.literal(msg),
                        (width - textWidth) / 2, height / 2 - 40, 0xFFFF0000, true);
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/AutoDodge.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

public class AutoDodge extends Module {
    public AutoDodge() {
        super("AutoDodge", Category.COMBAT);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null || client.world == null) return;

        Box box = client.player.getBoundingBox().expand(3.5);
        Entity threat = null;

        for (Entity e : client.world.getOtherEntities(client.player, box)) {
            if (e instanceof HostileEntity || e instanceof ProjectileEntity) {
                threat = e;
                break;
            }
        }

        if (threat != null) {
            Vec3d away = client.player.getPos().subtract(threat.getPos()).normalize();
            client.player.addVelocity(away.x * 1.2, 0.3, away.z * 1.2);
        }
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/BlockESP.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.settings.BooleanSetting;
import com.mojang.blaze3d.systems.RenderSystem;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;

public class BlockESP extends Module {
    private final BooleanSetting diamond = new BooleanSetting("Diamonds", true);
    private final BooleanSetting netherite = new BooleanSetting("Netherite", false);
    private final BooleanSetting emerald = new BooleanSetting("Emeralds", false);
    private final BooleanSetting gold = new BooleanSetting("Gold", false);

    public BlockESP() {
        super("BlockESP", Category.RENDER);
        addSetting(diamond);
        addSetting(netherite);
        addSetting(emerald);
        addSetting(gold);

        WorldRenderEvents.AFTER_TRANSLUCENT.register(context -> {
            if (!enabled) return;
            MinecraftClient client = MinecraftClient.getInstance();
            if (client.player == null || client.world == null) return;

            MatrixStack matrices = context.matrixStack();
            if (matrices == null) return;

            Vec3d camPos = context.camera().getPos();
            BlockPos playerPos = client.player.getBlockPos();
            int radius = 16;

            VertexConsumer consumer = context.consumers().getBuffer(RenderLayer.getLines());
            Matrix4f matrix = matrices.peek().getPositionMatrix();

            RenderSystem.disableDepthTest();
            RenderSystem.enableBlend();

            for (int x = -radius; x <= radius; x++) {
                for (int y = -radius; y <= radius; y++) {
                    for (int z = -radius; z <= radius; z++) {
                        BlockPos pos = playerPos.add(x, y, z);
                        Block block = client.world.getBlockState(pos).getBlock();

                        int color = -1;
                        if (block == Blocks.DIAMOND_ORE && diamond.value) color = 0xFF00FFFF;
                        else if (block == Blocks.ANCIENT_DEBRIS && netherite.value) color = 0xFF8B4513;
                        else if (block == Blocks.EMERALD_ORE && emerald.value) color = 0xFF00FF00;
                        else if (block == Blocks.GOLD_ORE && gold.value) color = 0xFFFFFF00;

                        if (color != -1) {
                            drawBox(consumer, matrix, pos, camPos, color);
                        }
                    }
                }
            }

            RenderSystem.enableDepthTest();
            RenderSystem.disableBlend();
        });
    }

    private void drawBox(VertexConsumer consumer, Matrix4f matrix, BlockPos pos, Vec3d camPos, int color) {
        double x1 = pos.getX() - camPos.x;
        double y1 = pos.getY() - camPos.y;
        double z1 = pos.getZ() - camPos.z;
        double x2 = x1 + 1;
        double y2 = y1 + 1;
        double z2 = z1 + 1;

        int r = (color >> 16) & 0xFF;
        int g = (color >> 8) & 0xFF;
        int b = color & 0xFF;
        int a = 255;

        // 12 рёбер куба
        line(consumer, matrix, x1, y1, z1, x2, y1, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z1, x2, y1, z2, r, g, b, a);
        line(consumer, matrix, x2, y1, z2, x1, y1, z2, r, g, b, a);
        line(consumer, matrix, x1, y1, z2, x1, y1, z1, r, g, b, a);

        line(consumer, matrix, x1, y2, z1, x2, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y2, z1, x2, y2, z2, r, g, b, a);
        line(consumer, matrix, x2, y2, z2, x1, y2, z2, r, g, b, a);
        line(consumer, matrix, x1, y2, z2, x1, y2, z1, r, g, b, a);

        line(consumer, matrix, x1, y1, z1, x1, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z1, x2, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z2, x2, y2, z2, r, g, b, a);
        line(consumer, matrix, x1, y1, z2, x1, y2, z2, r, g, b, a);
    }

    private void line(VertexConsumer consumer, Matrix4f matrix,
                      double x1, double y1, double z1,
                      double x2, double y2, double z2,
                      int r, int g, int b, int a) {
        consumer.vertex(matrix, (float) x1, (float) y1, (float) z1)
                .color(r, g, b, a).normal(0, 1, 0).next();
        consumer.vertex(matrix, (float) x2, (float) y2, (float) z2)
                .color(r, g, b, a).normal(0, 1, 0).next();
    }
}
"""

# ------------------------------------------------------------------
# Создание файлов на диск
# ------------------------------------------------------------------
def create_file(rel_path: str, content: str):
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"  [OK] {rel_path}")

FILES["src/main/java/com/novaclient/module/modules/BlockESP.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.settings.BooleanSetting;
import com.mojang.blaze3d.systems.RenderSystem;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;

public class BlockESP extends Module {
    private final BooleanSetting diamond = new BooleanSetting("Diamonds", true);
    private final BooleanSetting netherite = new BooleanSetting("Netherite", false);
    private final BooleanSetting emerald = new BooleanSetting("Emeralds", false);
    private final BooleanSetting gold = new BooleanSetting("Gold", false);

    public BlockESP() {
        super("BlockESP", Category.RENDER);
        addSetting(diamond);
        addSetting(netherite);
        addSetting(emerald);
        addSetting(gold);

        WorldRenderEvents.AFTER_TRANSLUCENT.register(context -> {
            if (!enabled) return;
            MinecraftClient client = MinecraftClient.getInstance();
            if (client.player == null || client.world == null) return;

            MatrixStack matrices = context.matrixStack();
            if (matrices == null) return;

            Vec3d camPos = context.camera().getPos();
            BlockPos playerPos = client.player.getBlockPos();
            int radius = 16;

            VertexConsumer consumer = context.consumers().getBuffer(RenderLayer.getLines());
            Matrix4f matrix = matrices.peek().getPositionMatrix();

            RenderSystem.disableDepthTest();
            RenderSystem.enableBlend();

            for (int x = -radius; x <= radius; x++) {
                for (int y = -radius; y <= radius; y++) {
                    for (int z = -radius; z <= radius; z++) {
                        BlockPos pos = playerPos.add(x, y, z);
                        Block block = client.world.getBlockState(pos).getBlock();

                        int color = -1;
                        if (block == Blocks.DIAMOND_ORE && diamond.value) color = 0xFF00FFFF;
                        else if (block == Blocks.ANCIENT_DEBRIS && netherite.value) color = 0xFF8B4513;
                        else if (block == Blocks.EMERALD_ORE && emerald.value) color = 0xFF00FF00;
                        else if (block == Blocks.GOLD_ORE && gold.value) color = 0xFFFFFF00;

                        if (color != -1) {
                            drawBox(consumer, matrix, pos, camPos, color);
                        }
                    }
                }
            }

            RenderSystem.enableDepthTest();
            RenderSystem.disableBlend();
        });
    }

    private void drawBox(VertexConsumer consumer, Matrix4f matrix, BlockPos pos, Vec3d camPos, int color) {
        double x1 = pos.getX() - camPos.x;
        double y1 = pos.getY() - camPos.y;
        double z1 = pos.getZ() - camPos.z;
        double x2 = x1 + 1;
        double y2 = y1 + 1;
        double z2 = z1 + 1;

        int r = (color >> 16) & 0xFF;
        int g = (color >> 8) & 0xFF;
        int b = color & 0xFF;
        int a = 255;

        // 12 рёбер куба
        line(consumer, matrix, x1, y1, z1, x2, y1, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z1, x2, y1, z2, r, g, b, a);
        line(consumer, matrix, x2, y1, z2, x1, y1, z2, r, g, b, a);
        line(consumer, matrix, x1, y1, z2, x1, y1, z1, r, g, b, a);

        line(consumer, matrix, x1, y2, z1, x2, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y2, z1, x2, y2, z2, r, g, b, a);
        line(consumer, matrix, x2, y2, z2, x1, y2, z2, r, g, b, a);
        line(consumer, matrix, x1, y2, z2, x1, y2, z1, r, g, b, a);

        line(consumer, matrix, x1, y1, z1, x1, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z1, x2, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z2, x2, y2, z2, r, g, b, a);
        line(consumer, matrix, x1, y1, z2, x1, y2, z2, r, g, b, a);
    }

    private void line(VertexConsumer consumer, Matrix4f matrix,
                      double x1, double y1, double z1,
                      double x2, double y2, double z2,
                      int r, int g, int b, int a) {
        // Вершина завершается автоматически при следующем вызове vertex() —
        // вызов .next() в 1.21+ не требуется.
        consumer.vertex(matrix, (float) x1, (float) y1, (float) z1)
                .color(r, g, b, a)
                .normal(0, 1, 0);

        consumer.vertex(matrix, (float) x2, (float) y2, (float) z2)
                .color(r, g, b, a)
                .normal(0, 1, 0);
    }
}
"""
FILES["src/main/java/com/novaclient/gui/ClickGUI.java"] = """\
package com.novaclient.gui;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.ModuleManager;
import com.novaclient.module.modules.BlockESP;
import com.novaclient.module.settings.BooleanSetting;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.InputUtil;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

import java.util.List;

public class ClickGUI extends Screen {
    private Category selectedCategory = Category.COMBAT;
    private Module waitingKeyFor = null;

    private static final int CAT_X = 40;
    private static final int CAT_Y = 40;
    private static final int CAT_W = 90;
    private static final int CAT_H = 22;
    private static final int CAT_GAP = 4;

    private static final int MOD_X = 40;
    private static final int MOD_Y = 76;
    private static final int MOD_W = 220;
    private static final int MOD_H = 22;
    private static final int MOD_GAP = 2;

    private static final int ORE_W = 50;
    private static final int ORE_H = 18;
    private static final int ORE_GAP = 4;

    public ClickGUI() {
        super(Text.literal("NovaClient"));
    }

    /**
     * Полностью отключаем стандартный blur. Ничего не рисуем,
     * чтобы Minecraft 1.21.4 не накладывал post-effect размытия.
     */
    @Override
    public void renderBackground(DrawContext context, int mouseX, int mouseY, float delta) {
        // Пусто — никакого blur.
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        // 1. super.render вызывает наш пустой renderBackground + children.
        //    Всё остальное рисуем ПОСЛЕ него, поверх всего.
        super.render(context, mouseX, mouseY, delta);

        context.drawTextWithShadow(this.textRenderer, "NovaClient", CAT_X, 20, 0xFF00AAFF);

        // ---------- Категории ----------
        int catX = CAT_X;
        for (Category cat : Category.values()) {
            boolean hovered = isHovered(mouseX, mouseY, catX, CAT_Y, CAT_W, CAT_H);
            boolean selected = cat == selectedCategory;

            int bg;
            if (selected) bg = 0xFF00AAFF;
            else if (hovered) bg = 0xFF3A3A3A;
            else bg = 0xFF1E1E1E;

            context.fill(catX, CAT_Y, catX + CAT_W, CAT_Y + CAT_H, bg);
            context.drawBorder(catX, CAT_Y, CAT_W, CAT_H, selected ? 0xFF55CCFF : 0xFF444444);

            int textW = this.textRenderer.getWidth(cat.name);
            context.drawTextWithShadow(this.textRenderer, cat.name,
                    catX + (CAT_W - textW) / 2, CAT_Y + 7,
                    selected ? 0xFFFFFFFF : 0xFFCCCCCC);

            catX += CAT_W + CAT_GAP;
        }

        // ---------- Модули ----------
        List<Module> modules = ModuleManager.getByCategory(selectedCategory);
        int modY = MOD_Y;
        for (Module module : modules) {
            boolean hovered = isHovered(mouseX, mouseY, MOD_X, modY, MOD_W, MOD_H);

            int bg;
            if (module.enabled) {
                bg = hovered ? 0xFF007A33 : 0xFF006022;
            } else {
                bg = hovered ? 0xFF3A3A3A : 0xFF1E1E1E;
            }
            context.fill(MOD_X, modY, MOD_X + MOD_W, modY + MOD_H, bg);
            context.drawBorder(MOD_X, modY, MOD_W, MOD_H,
                    module.enabled ? 0xFF44FF66 : 0xFF444444);

            context.drawTextWithShadow(this.textRenderer, module.name,
                    MOD_X + 6, modY + 7, 0xFFFFFFFF);

            String status = module.enabled ? "[ON]" : "[OFF]";
            int statusColor = module.enabled ? 0xFF44FF66 : 0xFF888888;
            int statusW = this.textRenderer.getWidth(status);
            context.drawTextWithShadow(this.textRenderer, status,
                    MOD_X + MOD_W - statusW - 6, modY + 7, statusColor);

            String keyName;
            if (module.key == -1) keyName = "NONE";
            else keyName = InputUtil.fromKeyCode(module.key, 0).getLocalizedText().getString();

            String keyDisplay = "[" + keyName + "]";
            int keyW = this.textRenderer.getWidth(keyDisplay);
            context.drawTextWithShadow(this.textRenderer, keyDisplay,
                    MOD_X + MOD_W - statusW - keyW - 12, modY + 7, 0xFFAA88FF);

            modY += MOD_H + MOD_GAP;

            // ---------- Под-кнопки выбора руд для BlockESP ----------
            if (module instanceof BlockESP blockEsp) {
                int bx = MOD_X;
                for (var setting : blockEsp.settings) {
                    if (setting instanceof BooleanSetting bs) {
                        boolean sHovered = isHovered(mouseX, mouseY, bx, modY, ORE_W, ORE_H);
                        int sBg;
                        if (bs.value) {
                            sBg = getOreColor(bs.name, sHovered);
                        } else {
                            sBg = sHovered ? 0xFF3A3A3A : 0xFF1A1A1A;
                        }
                        context.fill(bx, modY, bx + ORE_W, modY + ORE_H, sBg);
                        context.drawBorder(bx, modY, ORE_W, ORE_H,
                                bs.value ? 0xFFFFFFFF : 0xFF444444);

                        String shortName = shortOreName(bs.name);
                        int tw = this.textRenderer.getWidth(shortName);
                        context.drawTextWithShadow(this.textRenderer, shortName,
                                bx + (ORE_W - tw) / 2, modY + 5, 0xFFFFFFFF);

                        bx += ORE_W + ORE_GAP;
                    }
                }
                modY += ORE_H + MOD_GAP;
            }
        }

        // ---------- Индикатор захвата клавиши ----------
        if (waitingKeyFor != null) {
            String msg = "Press key for " + waitingKeyFor.name + "... (ESC = clear)";
            int w = this.textRenderer.getWidth(msg);
            context.fill(this.width / 2 - w / 2 - 10, this.height - 44,
                    this.width / 2 + w / 2 + 10, this.height - 20, 0xFF000000);
            context.drawTextWithShadow(this.textRenderer, msg,
                    this.width / 2 - w / 2, this.height - 36, 0xFFFFAA00);
        }
    }

    private int getOreColor(String name, boolean hovered) {
        return switch (name) {
            case "Diamonds" -> hovered ? 0xFF00FFFF : 0xFF0099AA;
            case "Netherite" -> hovered ? 0xFFCC6600 : 0xFF884400;
            case "Emeralds" -> hovered ? 0xFF00FF00 : 0xFF009900;
            case "Gold" -> hovered ? 0xFFFFFF00 : 0xFFAAAA00;
            default -> hovered ? 0xFF007A33 : 0xFF006022;
        };
    }

    private String shortOreName(String name) {
        return switch (name) {
            case "Diamonds" -> "Diam";
            case "Netherite" -> "Neth";
            case "Emeralds" -> "Emer";
            case "Gold" -> "Gold";
            default -> name;
        };
    }

    private boolean isHovered(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        // Категории
        int catX = CAT_X;
        for (Category cat : Category.values()) {
            if (isHovered(mouseX, mouseY, catX, CAT_Y, CAT_W, CAT_H)) {
                selectedCategory = cat;
                return true;
            }
            catX += CAT_W + CAT_GAP;
        }

        // Модули
        List<Module> modules = ModuleManager.getByCategory(selectedCategory);
        int modY = MOD_Y;
        for (Module module : modules) {
            if (isHovered(mouseX, mouseY, MOD_X, modY, MOD_W, MOD_H)) {
                if (button == 0) {
                    module.toggle();
                } else if (button == 1) {
                    waitingKeyFor = module;
                }
                return true;
            }
            modY += MOD_H + MOD_GAP;

            // Под-кнопки BlockESP
            if (module instanceof BlockESP blockEsp) {
                int bx = MOD_X;
                for (var setting : blockEsp.settings) {
                    if (setting instanceof BooleanSetting bs) {
                        if (isHovered(mouseX, mouseY, bx, modY, ORE_W, ORE_H)) {
                            if (button == 0) {
                                bs.toggle();
                            }
                            return true;
                        }
                        bx += ORE_W + ORE_GAP;
                    }
                }
                modY += ORE_H + MOD_GAP;
            }
        }

        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (waitingKeyFor != null) {
            if (keyCode == GLFW.GLFW_KEY_ESCAPE) {
                waitingKeyFor.key = -1;
            } else {
                waitingKeyFor.key = keyCode;
            }
            waitingKeyFor = null;
            return true;
        }

        if (keyCode == GLFW.GLFW_KEY_ESCAPE) {
            this.close();
            return true;
        }

        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/KillAura.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.decoration.ArmorStandEntity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;

public class KillAura extends Module {
    private static final double RANGE = 4.2;

    public KillAura() {
        super("KillAura", Category.COMBAT);
        ClientTickEvents.END_CLIENT_TICK.register(this::onClientTick);
    }

    private void onClientTick(MinecraftClient client) {
        if (!enabled) return;
        if (client.player == null || client.world == null || client.interactionManager == null) return;

        Box box = client.player.getBoundingBox().expand(RANGE);
        LivingEntity target = null;
        double bestDistSq = RANGE * RANGE;

        for (Entity e : client.world.getOtherEntities(client.player, box)) {
            if (!(e instanceof LivingEntity living)) continue;
            if (living == client.player) continue;
            if (living instanceof ArmorStandEntity) continue;
            if (living.isInvisible()) continue;
            if (!(living instanceof HostileEntity || living instanceof PlayerEntity)) continue;
            if (!living.isAlive()) continue;
            if (living.getHealth() <= 0.0f) continue;

            double distSq = living.squaredDistanceTo(client.player);
            if (distSq < bestDistSq) {
                bestDistSq = distSq;
                target = living;
            }
        }

        if (target == null) return;

        // Плавный поворот на цель
        double dx = target.getX() - client.player.getX();
        double dy = target.getEyeY() - client.player.getEyeY();
        double dz = target.getZ() - client.player.getZ();
        double horiz = Math.sqrt(dx * dx + dz * dz);
        float targetYaw = (float) (Math.toDegrees(Math.atan2(dz, dx)) - 90.0);
        float targetPitch = (float) (-Math.toDegrees(Math.atan2(dy, horiz)));

        float curYaw = client.player.getYaw();
        float curPitch = client.player.getPitch();
        float yawDiff = MathHelper.wrapDegrees(targetYaw - curYaw);
        float pitchDiff = targetPitch - curPitch;

        client.player.setYaw(curYaw + yawDiff * 0.5f);
        client.player.setPitch(MathHelper.clamp(curPitch + pitchDiff * 0.5f, -90.0f, 90.0f));

        // Атака с проверкой кулдауна
        if (client.player.getAttackCooldownProgress(0.5f) >= 1.0f) {
            client.interactionManager.attackEntity(client.player, target);
            client.player.swingHand(Hand.MAIN_HAND);
        }
    }
}

"""
FILES["src/main/java/com/novaclient/module/modules/AutoDodge.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

public class AutoDodge extends Module {
    private static final double RANGE = 3.5;
    private static final int COOLDOWN_TICKS = 10;

    private int cooldown = 0;

    public AutoDodge() {
        super("AutoDodge", Category.COMBAT);
        ClientTickEvents.END_CLIENT_TICK.register(this::onClientTick);
    }

    private void onClientTick(MinecraftClient client) {
        if (!enabled) {
            cooldown = 0;
            return;
        }
        if (client.player == null || client.world == null) return;

        if (cooldown > 0) {
            cooldown--;
            return;
        }

        if (!client.player.isOnGround()) return;

        Box box = client.player.getBoundingBox().expand(RANGE);
        Entity threat = null;
        double bestDistSq = RANGE * RANGE;

        for (Entity e : client.world.getOtherEntities(client.player, box)) {
            if (e instanceof HostileEntity || e instanceof ProjectileEntity) {
                double distSq = e.squaredDistanceTo(client.player);
                if (distSq < bestDistSq) {
                    bestDistSq = distSq;
                    threat = e;
                }
            }
        }

        if (threat == null) return;

        Vec3d toThreat = threat.getPos().subtract(client.player.getPos());
        toThreat = new Vec3d(toThreat.x, 0.0, toThreat.z);
        if (toThreat.lengthSquared() < 0.001) return;
        toThreat = toThreat.normalize();

        // Перпендикулярный вектор — уходим вбок от угрозы
        Vec3d perp = new Vec3d(-toThreat.z, 0.0, toThreat.x);

        client.player.setVelocity(perp.x * 1.2, 0.25, perp.z * 1.2);
        client.player.velocityModified = true;

        cooldown = COOLDOWN_TICKS;
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/BlockESP.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.settings.BooleanSetting;
import com.mojang.blaze3d.systems.RenderSystem;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;

public class BlockESP extends Module {
    private final BooleanSetting diamond = new BooleanSetting("Diamonds", true);
    private final BooleanSetting netherite = new BooleanSetting("Netherite", false);
    private final BooleanSetting emerald = new BooleanSetting("Emeralds", false);
    private final BooleanSetting gold = new BooleanSetting("Gold", false);

    public BlockESP() {
        super("BlockESP", Category.RENDER);
        addSetting(diamond);
        addSetting(netherite);
        addSetting(emerald);
        addSetting(gold);

        WorldRenderEvents.AFTER_TRANSLUCENT.register(context -> {
            if (!enabled) return;
            MinecraftClient client = MinecraftClient.getInstance();
            if (client.player == null || client.world == null) return;

            MatrixStack matrices = context.matrixStack();
            if (matrices == null) return;

            var consumers = context.consumers();
            if (consumers == null) return;

            Vec3d camPos = context.camera().getPos();
            BlockPos playerPos = client.player.getBlockPos();
            int radius = 16;

            VertexConsumer consumer = consumers.getBuffer(RenderLayer.getLines());
            Matrix4f matrix = matrices.peek().getPositionMatrix();

            RenderSystem.disableDepthTest();
            RenderSystem.enableBlend();

            for (int x = -radius; x <= radius; x++) {
                for (int y = -radius; y <= radius; y++) {
                    for (int z = -radius; z <= radius; z++) {
                        BlockPos pos = playerPos.add(x, y, z);
                        Block block = client.world.getBlockState(pos).getBlock();

                        int color = -1;
                        if ((block == Blocks.DIAMOND_ORE || block == Blocks.DEEPSLATE_DIAMOND_ORE) && diamond.value) {
                            color = 0xFF00FFFF;
                        } else if (block == Blocks.ANCIENT_DEBRIS && netherite.value) {
                            color = 0xFFCC6600;
                        } else if ((block == Blocks.EMERALD_ORE || block == Blocks.DEEPSLATE_EMERALD_ORE) && emerald.value) {
                            color = 0xFF00FF00;
                        } else if ((block == Blocks.GOLD_ORE || block == Blocks.DEEPSLATE_GOLD_ORE) && gold.value) {
                            color = 0xFFFFFF00;
                        }

                        if (color != -1) {
                            drawBox(consumer, matrix, pos, camPos, color);
                        }
                    }
                }
            }

            RenderSystem.enableDepthTest();
            RenderSystem.disableBlend();
        });
    }

    private void drawBox(VertexConsumer consumer, Matrix4f matrix, BlockPos pos, Vec3d camPos, int color) {
        double x1 = pos.getX() - camPos.x;
        double y1 = pos.getY() - camPos.y;
        double z1 = pos.getZ() - camPos.z;
        double x2 = x1 + 1.0;
        double y2 = y1 + 1.0;
        double z2 = z1 + 1.0;

        int r = (color >> 16) & 0xFF;
        int g = (color >> 8) & 0xFF;
        int b = color & 0xFF;
        int a = 255;

        // Нижнее основание
        line(consumer, matrix, x1, y1, z1, x2, y1, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z1, x2, y1, z2, r, g, b, a);
        line(consumer, matrix, x2, y1, z2, x1, y1, z2, r, g, b, a);
        line(consumer, matrix, x1, y1, z2, x1, y1, z1, r, g, b, a);

        // Верхнее основание
        line(consumer, matrix, x1, y2, z1, x2, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y2, z1, x2, y2, z2, r, g, b, a);
        line(consumer, matrix, x2, y2, z2, x1, y2, z2, r, g, b, a);
        line(consumer, matrix, x1, y2, z2, x1, y2, z1, r, g, b, a);

        // Вертикальные рёбра
        line(consumer, matrix, x1, y1, z1, x1, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z1, x2, y2, z1, r, g, b, a);
        line(consumer, matrix, x2, y1, z2, x2, y2, z2, r, g, b, a);
        line(consumer, matrix, x1, y1, z2, x1, y2, z2, r, g, b, a);
    }

    private void line(VertexConsumer consumer, Matrix4f matrix,
                      double x1, double y1, double z1,
                      double x2, double y2, double z2,
                      int r, int g, int b, int a) {
        // В 1.21+ .next() не нужен — вершина завершается автоматически.
        consumer.vertex(matrix, (float) x1, (float) y1, (float) z1)
                .color(r, g, b, a)
                .normal(0.0f, 1.0f, 0.0f);
        consumer.vertex(matrix, (float) x2, (float) y2, (float) z2)
                .color(r, g, b, a)
                .normal(0.0f, 1.0f, 0.0f);
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/KillAura.java"] = """\

package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.decoration.ArmorStandEntity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;

public class KillAura extends Module {
    private static final double RANGE = 4.5;

    public KillAura() {
        super("KillAura", Category.COMBAT);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null || client.world == null || client.interactionManager == null) return;

        Box box = client.player.getBoundingBox().expand(RANGE);
        LivingEntity target = null;
        double bestDistSq = RANGE * RANGE;

        for (Entity e : client.world.getOtherEntities(client.player, box)) {
            if (!(e instanceof LivingEntity living)) continue;
            if (living == client.player) continue;
            if (living instanceof ArmorStandEntity) continue;
            if (living.isInvisible()) continue;
            if (!living.isAlive()) continue;
            if (living.getHealth() <= 0.0f) continue;
            if (!(living instanceof HostileEntity || living instanceof PlayerEntity)) continue;

            double distSq = living.squaredDistanceTo(client.player);
            if (distSq < bestDistSq) {
                bestDistSq = distSq;
                target = living;
            }
        }

        if (target == null) return;

        // Центр хитбокса цели
        Vec3d targetCenter = target.getBoundingBox().getCenter();
        Vec3d eyePos = client.player.getEyePos();

        double dx = targetCenter.x - eyePos.x;
        double dy = targetCenter.y - eyePos.y;
        double dz = targetCenter.z - eyePos.z;
        double horiz = Math.sqrt(dx * dx + dz * dz);

        float targetYaw = (float) (Math.toDegrees(Math.atan2(dz, dx)) - 90.0);
        float targetPitch = (float) (-Math.toDegrees(Math.atan2(dy, horiz)));

        // Плавный поворот
        float curYaw = client.player.getYaw();
        float curPitch = client.player.getPitch();
        float yawDelta = MathHelper.wrapDegrees(targetYaw - curYaw);
        float pitchDelta = targetPitch - curPitch;
        client.player.setYaw(curYaw + yawDelta * 0.6f);
        client.player.setPitch(MathHelper.clamp(curPitch + pitchDelta * 0.6f, -90.0f, 90.0f));

        // Атака с проверкой кулдауна
        if (client.player.getAttackCooldownProgress(0.5f) >= 0.9f) {
            client.interactionManager.attackEntity(client.player, target);
            client.player.swingHand(Hand.MAIN_HAND);
        }
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/AutoDodge.java"] = """\

package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

public class AutoDodge extends Module {
    private static final double RANGE = 4.0;
    private static final int COOLDOWN_TICKS = 12;

    private int cooldown = 0;

    public AutoDodge() {
        super("AutoDodge", Category.COMBAT);
    }

    @Override
    public void onDisable() {
        cooldown = 0;
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null || client.world == null) return;

        if (cooldown > 0) {
            cooldown--;
            return;
        }

        Box box = client.player.getBoundingBox().expand(RANGE);
        Entity threat = null;
        double bestDistSq = RANGE * RANGE;

        for (Entity e : client.world.getOtherEntities(client.player, box)) {
            if (e instanceof HostileEntity) {
                double d = e.squaredDistanceTo(client.player);
                if (d < bestDistSq) {
                    bestDistSq = d;
                    threat = e;
                }
            } else if (e instanceof ProjectileEntity proj) {
                // Только чужие снаряды (не выпущенные самим игроком)
                if (proj.getOwner() == client.player) continue;
                double d = e.squaredDistanceTo(client.player);
                if (d < bestDistSq) {
                    bestDistSq = d;
                    threat = e;
                }
            }
        }

        if (threat == null) return;

        // Направление от игрока к угрозе (в горизонтальной плоскости)
        Vec3d toThreat = threat.getPos().subtract(client.player.getPos());
        toThreat = new Vec3d(toThreat.x, 0.0, toThreat.z);
        if (toThreat.lengthSquared() < 0.0001) return;
        toThreat = toThreat.normalize();

        // Перпендикуляр — уходим вбок от линии атаки
        Vec3d dodgeVec = new Vec3d(-toThreat.z, 0.0, toThreat.x);

        double vy = Math.max(client.player.getVelocity().y, 0.2);
        client.player.setVelocity(dodgeVec.x * 1.1, vy, dodgeVec.z * 1.1);
        client.player.velocityModified = true;

        cooldown = COOLDOWN_TICKS;
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/BlockESP.java"] = """\


package com.novaclient.module.modules;
import net.minecraft.client.render.BuiltBuffer;


import com.mojang.blaze3d.systems.RenderSystem;
import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.module.settings.BooleanSetting;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gl.ShaderProgramKeys;
import net.minecraft.client.render.BufferBuilder;
import net.minecraft.client.render.BufferRenderer;
import net.minecraft.client.render.Tessellator;
import net.minecraft.client.render.VertexFormat;
import net.minecraft.client.render.VertexFormats;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;

public class BlockESP extends Module {
    private static final int RADIUS = 16;

    private final BooleanSetting diamond = new BooleanSetting("Diamonds", true);
    private final BooleanSetting netherite = new BooleanSetting("Netherite", false);
    private final BooleanSetting emerald = new BooleanSetting("Emeralds", false);
    private final BooleanSetting gold = new BooleanSetting("Gold", false);

    public BlockESP() {
        super("BlockESP", Category.RENDER);
        addSetting(diamond);
        addSetting(netherite);
        addSetting(emerald);
        addSetting(gold);

        WorldRenderEvents.AFTER_TRANSLUCENT.register(context -> {
            if (!enabled) return;
            MinecraftClient client = MinecraftClient.getInstance();
            if (client.player == null || client.world == null) return;

            MatrixStack matrices = context.matrixStack();
            if (matrices == null) return;

            Vec3d camPos = context.camera().getPos();
            BlockPos playerPos = client.player.getBlockPos();

            Matrix4f matrix = matrices.peek().getPositionMatrix();

            RenderSystem.enableBlend();
            RenderSystem.defaultBlendFunc();
            RenderSystem.disableCull();
            RenderSystem.disableDepthTest();
            RenderSystem.setShader(ShaderProgramKeys.POSITION_COLOR);

            BufferBuilder buffer = Tessellator.getInstance().begin(
                    VertexFormat.DrawMode.DEBUG_LINES,
                    VertexFormats.POSITION_COLOR
            );

            boolean hasVerts = false;

            for (int x = -RADIUS; x <= RADIUS; x++) {
                for (int y = -RADIUS; y <= RADIUS; y++) {
                    for (int z = -RADIUS; z <= RADIUS; z++) {
                        BlockPos pos = playerPos.add(x, y, z);
                        Block block = client.world.getBlockState(pos).getBlock();

                        int color = -1;
                        if ((block == Blocks.DIAMOND_ORE || block == Blocks.DEEPSLATE_DIAMOND_ORE) && diamond.value) {
                            color = 0xFF00FFFF;
                        } else if (block == Blocks.ANCIENT_DEBRIS && netherite.value) {
                            color = 0xFFCC6600;
                        } else if ((block == Blocks.EMERALD_ORE || block == Blocks.DEEPSLATE_EMERALD_ORE) && emerald.value) {
                            color = 0xFF00FF00;
                        } else if ((block == Blocks.GOLD_ORE || block == Blocks.DEEPSLATE_GOLD_ORE) && gold.value) {
                            color = 0xFFFFFF00;
                        }

                        if (color == -1) continue;

                        double x1 = pos.getX() - camPos.x;
                        double y1 = pos.getY() - camPos.y;
                        double z1 = pos.getZ() - camPos.z;
                        double x2 = x1 + 1.0;
                        double y2 = y1 + 1.0;
                        double z2 = z1 + 1.0;

                        int r = (color >> 16) & 0xFF;
                        int g = (color >> 8) & 0xFF;
                        int b = color & 0xFF;
                        int a = 255;

                        addBoxLines(buffer, matrix, x1, y1, z1, x2, y2, z2, r, g, b, a);
                        hasVerts = true;
                    }
                }
            }

            if (hasVerts) {
                BuiltBuffer built = buffer.end();
                BufferRenderer.drawWithGlobalProgram(built);
            }

            RenderSystem.enableDepthTest();
            RenderSystem.enableCull();
            RenderSystem.disableBlend();
        });
    }

    private void addBoxLines(BufferBuilder buffer, Matrix4f matrix,
                             double x1, double y1, double z1,
                             double x2, double y2, double z2,
                             int r, int g, int b, int a) {
        // Нижнее основание
        line(buffer, matrix, x1, y1, z1, x2, y1, z1, r, g, b, a);
        line(buffer, matrix, x2, y1, z1, x2, y1, z2, r, g, b, a);
        line(buffer, matrix, x2, y1, z2, x1, y1, z2, r, g, b, a);
        line(buffer, matrix, x1, y1, z2, x1, y1, z1, r, g, b, a);

        // Верхнее основание
        line(buffer, matrix, x1, y2, z1, x2, y2, z1, r, g, b, a);
        line(buffer, matrix, x2, y2, z1, x2, y2, z2, r, g, b, a);
        line(buffer, matrix, x2, y2, z2, x1, y2, z2, r, g, b, a);
        line(buffer, matrix, x1, y2, z2, x1, y2, z1, r, g, b, a);

        // Вертикальные рёбра
        line(buffer, matrix, x1, y1, z1, x1, y2, z1, r, g, b, a);
        line(buffer, matrix, x2, y1, z1, x2, y2, z1, r, g, b, a);
        line(buffer, matrix, x2, y1, z2, x2, y2, z2, r, g, b, a);
        line(buffer, matrix, x1, y1, z2, x1, y2, z2, r, g, b, a);
    }

    private void line(BufferBuilder buffer, Matrix4f matrix,
                      double x1, double y1, double z1,
                      double x2, double y2, double z2,
                      int r, int g, int b, int a) {
        buffer.vertex(matrix, (float) x1, (float) y1, (float) z1)
                .color(r, g, b, a);
        buffer.vertex(matrix, (float) x2, (float) y2, (float) z2)
                .color(r, g, b, a);
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/AutoEat.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.component.DataComponentTypes;

public class AutoEat extends Module {
    public AutoEat() {
        super("AutoEat", Category.PLAYER);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null) return;

        int food = client.player.getHungerManager().getFoodLevel();

        if (food <= 14) {
            for (int i = 0; i < 9; i++) {
                var stack = client.player.getInventory().getStack(i);
                if (!stack.isEmpty() && stack.contains(DataComponentTypes.FOOD)) {
                    client.player.getInventory().selectedSlot = i;
                    client.options.useKey.setPressed(true);
                    return;
                }
            }
        } else {
            client.options.useKey.setPressed(false);
        }
    }

    @Override
    public void onDisable() {
        MinecraftClient.getInstance().options.useKey.setPressed(false);
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/Jesus.java"] = """\
package com.novaclient.module.modules;
import net.minecraft.registry.tag.FluidTags;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.minecraft.client.MinecraftClient;

import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

public class Jesus extends Module {
    public Jesus() {
        super("Jesus", Category.MOVEMENT);
    }

    @Override
    public void onTick(MinecraftClient client) {
        if (client.player == null || client.world == null) return;

        var player = client.player;
        Vec3d vel = player.getVelocity();

        boolean inWater = player.isTouchingWater();
        boolean inLava = player.isInLava();

        if (inWater || inLava) {
            // Шифт — позволяем нырять
            if (player.isSneaking()) return;

            double fluidHeight;
            if (inWater) {
                fluidHeight = player.getFluidHeight(FluidTags.WATER);
            } else {
                fluidHeight = player.getFluidHeight(FluidTags.LAVA);
            }

            if (fluidHeight < 0.8) {
                // Мы у поверхности — стоим как на твёрдом полу
                player.setVelocity(vel.x, 0.0, vel.z);
                player.setOnGround(true);
            } else {
                // В глубине — плавно выталкиваем вверх
                player.setVelocity(vel.x, 0.12, vel.z);
            }

            player.velocityModified = true;
            player.fallDistance = 0.0f;
            return;
        }

        // Игрок прямо над жидкостью (но ещё не касается) — гасим падение
        BlockPos below = player.getBlockPos().down();
        if (!client.world.getBlockState(below).getFluidState().isEmpty()) {
            player.setOnGround(true);
            if (vel.y < 0) {
                player.setVelocity(vel.x, 0.0, vel.z);
                player.velocityModified = true;
            }
            player.fallDistance = 0.0f;
        }
    }
}
"""
FILES["src/main/java/com/novaclient/module/ModuleManager.java"] = """\
package com.novaclient.module;

import com.novaclient.module.modules.*;
import net.minecraft.client.MinecraftClient;

import java.util.ArrayList;
import java.util.List;

public class ModuleManager {
    public static final List<Module> MODULES = new ArrayList<>();

    public void init() {
        // Combat
        MODULES.add(new KillAura());
        MODULES.add(new AutoDodge());

        // Movement
        MODULES.add(new Flight());
        MODULES.add(new Speed());
        MODULES.add(new Spider());
        MODULES.add(new Jesus());

        // Player
        MODULES.add(new AutoTotem());
        MODULES.add(new AutoEat());

        // Render
        MODULES.add(new ArmorAlert());
        MODULES.add(new BlockESP());
    }

    public void onTick() {
        MinecraftClient client = MinecraftClient.getInstance();
        for (Module module : MODULES) {
            if (module.enabled) {
                module.onTick(client);
            }
        }
    }

    public static List<Module> getByCategory(Category category) {
        List<Module> list = new ArrayList<>();
        for (Module m : MODULES) {
            if (m.category == category) list.add(m);
        }
        return list;
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/AutoEat.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.item.ItemStack;

public class AutoEat extends Module {
    private boolean isEating = false;

    public AutoEat() {
        super("AutoEat", Category.PLAYER);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null || client.world == null || client.options == null) {
                return;
            }
           if (!this.enabled) {
                if (isEating) {
                    client.options.useKey.setPressed(false);
                    isEating = false;
                }
                return;
            }
            if (14 >= client.player.getHungerManager().getFoodLevel()) {
                int foodSlot = -1;
                for (int i = 0; 9 >= i + 1; i++) {
                    ItemStack stack = client.player.getInventory().getStack(i);
                    if (!stack.isEmpty() && stack.contains(DataComponentTypes.FOOD)) {
                        foodSlot = i;
                        break;
                    }
                }
                if (foodSlot != -1) {
                    client.player.getInventory().selectedSlot = foodSlot;
                    client.options.useKey.setPressed(true);
                    isEating = true;
                }
            } else if (isEating) {
                client.options.useKey.setPressed(false);
                isEating = false;
            }
        });
    }


    public void onDisable() {
        super.onDisable();
        isEating = false;
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/AutoDodge.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

public class AutoDodge extends Module {
    private int cooldown = 0;

    public AutoDodge() {
        super("AutoDodge", Category.COMBAT);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (!this.enabled || client.player == null || client.world == null) {
                return;
            }
            if (cooldown >= 1) {
                cooldown--;
                return;
            }
            Entity threat = null;
            double closestDist = 4.0;
            for (Entity entity : client.world.getEntities()) {
                if (entity == client.player || !entity.isAlive()) continue;
                if (entity instanceof HostileEntity || entity instanceof PlayerEntity || entity instanceof ProjectileEntity) {
                    double dist = client.player.distanceTo(entity);
                    if (closestDist >= dist) {
                        closestDist = dist;
                        threat = entity;
                    }
                }
            }
            if (threat != null) {
                Vec3d pPos = client.player.getPos();
                Vec3d tPos = threat.getPos();
                double dx = pPos.x - tPos.x;
                double dz = pPos.z - tPos.z;
                double len = Math.sqrt(dx * dx + dz * dz);
                if (0.001 >= len) {
                    dx = 1.0;
                    dz = 0.0;
                    len = 1.0;
                }
                double perpX = -dz / len;
                double perpZ = dx / len;
                double targetX = pPos.x + perpX * 3.0;
                double targetZ = pPos.z
                + perpZ * 3.0;
                BlockPos feetPos = BlockPos.ofFloored(targetX, pPos.y, targetZ);
                BlockPos headPos = feetPos.up();
                if (!client.world.getBlockState(feetPos).isSolidBlock(client.world, feetPos)
                        && !client.world.getBlockState(headPos).isSolidBlock(client.world, headPos)) {
                    client.player.setPosition(targetX, pPos.y, targetZ);
                    client.player.setVelocity(0, 0, 0);
                    cooldown = 20;
                }
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/BlockESP.java"] = """\
package com.novaclient.module.modules;

import com.mojang.blaze3d.systems.RenderSystem;
import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.VertexRendering;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

public class BlockESP extends Module {
    public BlockESP() {
        super("BlockESP", Category.RENDER);
        WorldRenderEvents.LAST.register(context -> {
            MinecraftClient client = MinecraftClient.getInstance();
            if (!this.enabled || client.player == null || client.world == null) {
                return;
            }
            MatrixStack matrices = context.matrixStack();
            VertexConsumerProvider consumers = context.consumers();
            if (matrices == null || consumers == null) {
                return;
            }
            Vec3d cam = context.camera().getPos();
            BlockPos center = client.player.getBlockPos();
            int radius = 16;

            matrices.push();
            matrices.translate(-cam.x, -cam.y, -cam.z);
            RenderSystem.disableDepthTest();

            for (int x = -radius; radius >= x; x++) {
                for (int y = -radius; radius >= y; y++) {
                    for (int z = -radius; radius >= z; z++) {
                        BlockPos pos = center.add(x, y, z);
                        Block block = client.world.getBlockState(pos).getBlock();
                        float r = -1f, g = 0f, b = 0f;

                        if (block == Blocks.DIAMOND_ORE || block == Blocks.DEEPSLATE_DIAMOND_ORE) {
                            r = 0.0f; g = 1.0f; b = 1.0f;
                        } else if (block == Blocks.ANCIENT_DEBRIS) {
                            r = 1.0f; g = 0.25f; b = 0.0f;
                        } else if (block == Blocks.EMERALD_ORE || block == Blocks.DEEPSLATE_EMERALD_ORE) {
                            r = 0.0f; g = 1.0f; b = 0.2f;
                        } else if (block == Blocks.GOLD_ORE || block == Blocks.DEEPSLATE_GOLD_ORE) {
                            r = 1.0f; g = 0.85f; b = 0.0f;
                        }

                        if (r >= 0f) {
                            VertexRendering.drawBox(
                                    matrices,
                                    consumers.getBuffer(RenderLayer.getLines()),
                                    pos.getX(), pos.getY(), pos.getZ(),
                                    pos.getX() + 1.0, pos.getY() + 1.0, pos.getZ() + 1.0,
                                    r, g, b, 1.0f
                            );
                        }
                    }
                }
            }

            if (consumers instanceof VertexConsumerProvider.Immediate immediate) {
                immediate.draw(RenderLayer.getLines());
            }
            RenderSystem.enableDepthTest();
            matrices.pop();
        });
    }
}
"""
FILES["src/main/java/com/novaclient/module/modules/KillAura.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.setting.BooleanSetting;
import com.novaclient.setting.NumberSetting;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.decoration.ArmorStandEntity;
import net.minecraft.util.Hand;

public class KillAura extends Module {
    private final NumberSetting range = new NumberSetting("Range", 3.0, 6.0, 4.2, 0.1);
    private final NumberSetting delay = new NumberSetting("Delay", 0, 20, 12, 1);
    private final BooleanSetting onlyCrits = new BooleanSetting("OnlyCrits", false);
    private int timer = 0;

    public KillAura() {
        super("KillAura", Category.COMBAT);
        addSetting(range);
        addSetting(delay);
        addSetting(onlyCrits);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (!this.enabled || client.player == null || client.world == null || client.interactionManager == null) {
                return;
            }
            if (timer >= 1) {
                timer--;
                return;
            }
            if (onlyCrits.getValue()) {
                boolean isFalling = client.player.fallDistance >= 0.05f && !client.player.isOnGround() && !client.player.isTouchingWater();
                if (!isFalling) {
                    return;
                }
            }
            Entity target = null;
            double bestDist = range.getValue();
            for (Entity e : client.world.getEntities()) {
                if (e == client.player || !e.isAlive()) continue;
                if (e instanceof LivingEntity && !(e instanceof ArmorStandEntity)) {
                    double d = client.player.distanceTo(e);
                    if (bestDist >= d) {
                        bestDist = d;
                        target = e;
                    }
                }
            }
            if (target != null) {
                client.interactionManager.attackEntity(client.player, target);
                client.player.swingHand(Hand.MAIN_HAND);
                timer = (int) delay.getValue();
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/AimBot.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.setting.NumberSetting;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.decoration.ArmorStandEntity;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;

public class AimBot extends Module {
    private final NumberSetting range = new NumberSetting("Range", 3.0, 8.0, 4.5, 0.5);
    private final NumberSetting speed = new NumberSetting("Speed", 1.0, 20.0, 8.0, 1.0);

    public AimBot() {
        super("AimBot", Category.COMBAT);
        addSetting(range);
        addSetting(speed);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (!this.enabled || client.player == null || client.world == null) {
                return;
            }
            Entity target = null;
            double bestDist = range.getValue();
            for (Entity e : client.world.getEntities()) {
                if (e == client.player || !e.isAlive()) continue;
                if (e instanceof LivingEntity && !(e instanceof ArmorStandEntity)) {
                    double d = client.player.distanceTo(e);
                    if (bestDist >= d) {
                        bestDist = d;
                        target = e;
                    }
                }
            }
            if (target != null) {
                Vec3d eyes = client.player.getEyePos();
                Vec3d aim = target.getPos().add(0, target.getHeight() * 0.75, 0);
                double dx = aim.x - eyes.x;
                double dy = aim.y - eyes.y;
                double dz = aim.z - eyes.z;
                double distXZ = Math.sqrt(dx * dx + dz * dz);
                float targetYaw = (float) (Math.toDegrees(Math.atan2(dz, dx)) - 90.0);
                float targetPitch = (float) (-Math.toDegrees(Math.atan2(dy, distXZ)));
                float step = (float) speed.getValue();
                float yawDiff = MathHelper.wrapDegrees(targetYaw - client.player.getYaw());
                float pitchDiff = MathHelper.wrapDegrees(targetPitch - client.player.getPitch());
                client.player.setYaw(client.player.getYaw() + MathHelper.clamp(yawDiff, -step, step));
                client.player.setPitch(MathHelper.clamp(client.player.getPitch() + MathHelper.clamp(pitchDiff, -step, step), -90.0f, 90.0f));
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/TriggerBot.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.decoration.ArmorStandEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.EntityHitResult;

public class TriggerBot extends Module {
    public TriggerBot() {
        super("TriggerBot", Category.COMBAT);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (!this.enabled || client.player == null || client.world == null || client.interactionManager == null) {
                return;
            }
            if (client.player.getAttackCooldownProgress(0.5f) >= 0.95f) {
                if (client.crosshairTarget instanceof EntityHitResult hitResult) {
                    Entity target = hitResult.getEntity();
                    if (target instanceof LivingEntity && !(target instanceof ArmorStandEntity) && target.isAlive() && target != client.player) {
                        client.interactionManager.attackEntity(client.player, target);
                        client.player.swingHand(Hand.MAIN_HAND);
                    }
                }
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/AutoEat.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import com.novaclient.setting.BooleanSetting;
import com.novaclient.setting.NumberSetting;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;

public class AutoEat extends Module {
    private final NumberSetting hunger = new NumberSetting("Hunger", 1, 19, 18, 1);
    private final BooleanSetting onlyApples = new BooleanSetting("OnlyApples", false);
    private final BooleanSetting infiniteGapple = new BooleanSetting("InfiniteApple", false);
    private boolean isEating = false;

    public AutoEat() {
        super("AutoEat", Category.PLAYER);
        addSetting(hunger);
        addSetting(onlyApples);
        addSetting(infiniteGapple);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null || client.world == null || client.options == null) {
                return;
            }
            if (!this.enabled) {
                if (isEating) {
                    client.options.useKey.setPressed(false);
                    isEating = false;
                }
                return;
            }
            boolean needEat = infiniteGapple.getValue() || ((int) hunger.getValue() >= client.player.getHungerManager().getFoodLevel());
            if (needEat) {
                int foodSlot = -1;
                for (int i = 0; 9 >= i + 1; i++) {
                    ItemStack stack = client.player.getInventory().getStack(i);
                    if (stack.isEmpty()) continue;
                    if (onlyApples.getValue() || infiniteGapple.getValue()) {
                        if (stack.isOf(Items.APPLE) || stack.isOf(Items.GOLDEN_APPLE) || stack.isOf(Items.ENCHANTED_GOLDEN_APPLE)) {
                            foodSlot = i;
                            break;
                        }
                    } else if (stack.contains(DataComponentTypes.FOOD)) {
                        foodSlot = i;
                        break;
                    }
                }
                if (foodSlot != -1) {
                    client.player.getInventory().selectedSlot = foodSlot;
                    client.options.useKey.setPressed(true);
                    isEating = true;
                } else if (isEating) {
                    client.options.useKey.setPressed(false);
                    isEating = false;
                }
            } else if (isEating) {
                client.options.useKey.setPressed(false);
                isEating = false;
            }
        });
    }

    public void onDisable() {
        super.onDisable();
        isEating = false;
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/Fullbright.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;

public class Fullbright extends Module {
    public Fullbright() {
        super("Fullbright", Category.RENDER);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null) return;
            if (this.enabled) {
                client.player.addStatusEffect(new StatusEffectInstance(StatusEffects.NIGHT_VISION, 400, 0, false, false, false));
            } else if (client.player.hasStatusEffect(StatusEffects.NIGHT_VISION)) {
                StatusEffectInstance effect = client.player.getStatusEffect(StatusEffects.NIGHT_VISION);
                if (effect != null && !effect.shouldShowIcon()) client.player.removeStatusEffect(StatusEffects.NIGHT_VISION);
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/modules/BlockESP.java"] = """\
package com.novaclient.module.modules;

import com.novaclient.module.Category;
import com.novaclient.module.Module;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.debug.DebugRenderer;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;

public class BlockESP extends Module {
    public BlockESP() {
        super("BlockESP", Category.RENDER);
        WorldRenderEvents.AFTER_ENTITIES.register(context -> {
            MinecraftClient client = MinecraftClient.getInstance();
            if (!this.enabled || client.player == null || client.world == null || context.matrixStack() == null || context.consumers() == null) return;
            BlockPos center = client.player.getBlockPos();
            int radius = 14;
            for (int x = -radius; radius >= x; x++) {
                for (int y = -radius; radius >= y; y++) {
                    for (int z = -radius; radius >= z; z++) {
                        BlockPos pos = center.add(x, y, z);
                        Block block = client.world.getBlockState(pos).getBlock();
                        float r = -1f, g = 0f, b = 0f;
                        if (block == Blocks.DIAMOND_ORE || block == Blocks.DEEPSLATE_DIAMOND_ORE) { r = 0.0f; g = 1.0f; b = 1.0f; }
                        else if (block == Blocks.ANCIENT_DEBRIS) { r = 1.0f; g = 0.2f; b = 0.0f; }
                        else if (block == Blocks.EMERALD_ORE || block == Blocks.DEEPSLATE_EMERALD_ORE) { r = 0.0f; g = 1.0f; b = 0.2f; }
                        else if (block == Blocks.GOLD_ORE || block == Blocks.DEEPSLATE_GOLD_ORE) { r = 1.0f; g = 0.85f; b = 0.0f; }
                        if (r >= 0f) DebugRenderer.drawBox(context.matrixStack(), context.consumers(), new Box(pos), r, g, b, 0.35f);
                    }
                }
            }
        });
    }
}
"""

FILES["src/main/java/com/novaclient/module/ModuleManager.java"] = """\
package com.novaclient.module;

import com.novaclient.module.modules.*;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class ModuleManager {
    public static final List MODULES = new ArrayList<>();
    private static final Map WAS_PRESSED = new HashMap<>();
    private static boolean bindListenerRegistered = false;

    public static void init() {
        MODULES.clear();
        MODULES.add(new Flight());
        MODULES.add(new Speed());
        MODULES.add(new Jesus());
        MODULES.add(new KillAura());
        MODULES.add(new AimBot());
        MODULES.add(new TriggerBot());
        MODULES.add(new AutoDodge());
        MODULES.add(new AutoTotem());
        MODULES.add(new AutoEat());
        MODULES.add(new Fullbright());
        MODULES.add(new BlockESP());

        if (!bindListenerRegistered) {
            bindListenerRegistered = true;
            ClientTickEvents.END_CLIENT_TICK.register(client -> {
                if (client.player == null || client.currentScreen != null || client.getWindow() == null) return;
                long handle = client.getWindow().getHandle();
                for (Object obj : MODULES) {
                    Module m = (Module) obj;
                    int key = m.getKey();
                    if (key >= 32) {
                        boolean pressed = GLFW.glfwGetKey(handle, key) == GLFW.GLFW_PRESS;
                        boolean prev = WAS_PRESSED.getOrDefault(m, false);
                        if (pressed && !prev) {
                            m.toggle();
                            client.player.sendMessage(Text.literal("[NovaClient] " + m.getName() + ": " + (m.isEnabled() ? "ON" : "OFF")), true);
                        }
                        WAS_PRESSED.put(m, pressed);
                    }
                }
            });
        }
    }

    public static List getModulesByCategory(Category category) {
        List list = new ArrayList<>();
        for (Object obj : MODULES) {
            Module m = (Module) obj;
            if (m.getCategory() == category) list.add(m);
        }
        return list;
    }
}
"""
FILES["src/main/java/com/novaclient/setting/NumberSetting.java"] = """\
package com.novaclient.setting;

public class NumberSetting {
    private final String name;
    private final double min;
    private final double max;
    private double value;
    private final double increment;

    public NumberSetting(String name, double min, double max, double defaultValue, double increment) {
        this.name = name;
        this.min = min;
        this.max = max;
        this.value = defaultValue;
        this.increment = increment;
    }

    public String getName() { return name; }
    public double getMin() { return min; }
    public double getMax() { return max; }
    public double getValue() { return value; }
    public double getIncrement() { return increment; }
    public void setValue(double value) { this.value = Math.max(min, Math.min(max, value)); }
}
"""

FILES["src/main/java/com/novaclient/setting/BooleanSetting.java"] = """\
package com.novaclient.setting;

public class BooleanSetting {
    private final String name;
    private boolean value;

    public BooleanSetting(String name, boolean defaultValue) {
        this.name = name;
        this.value = defaultValue;
    }

    public String getName() { return name; }
    public boolean getValue() { return value; }
    public void setValue(boolean value) { this.value = value; }
    public void toggle() { this.value = !this.value; }
}
"""
def main():
    if ROOT.exists():
        print(f"⚠️  Папка {ROOT} уже существует. Файлы будут перезаписаны.")
    else:
        print(f"📁 Создаю папку {ROOT}")
        ROOT.mkdir(parents=True, exist_ok=True)

    for rel_path, content in FILES.items():
        create_file(rel_path, content)

    print()
    print(f"✅ Проект NovaClient создан в {ROOT}")
    print()
    print("Следующие шаги:")
    print(f"  cd {ROOT}")
    print("  gradle build")
    print()
    print("Или (при наличии Gradle Wrapper):")
    print(f"  cd {ROOT}")
    print("  gradlew build")


if __name__ == "__main__":
    main()

