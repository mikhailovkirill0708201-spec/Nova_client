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
import net.minecraft.co
