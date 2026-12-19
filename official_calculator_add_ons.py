# -*- coding: utf-8 -*-
"""
@author: Herodirk

Official Minion Calculator Add-ons.
A collection of add-ons made by Herodirk.

The Official Add-ons include:
- Minion Crafting
- Days to Repay Setup
- Basic Minion Loop
- Bad Luck Inferno
- Inferno Minion Loop
- Old Corrupted Frags (inactive)
- Old Enchanted Hopper (inactive)
"""

import numpy as np
from copy import deepcopy
import math

class Calc_add_ons():
    def __init__(self, calculator):
        self.calc = calculator

        collections_list = {self.calc.md.get_display(item_data["collection"]): item_data["collection"] for item_data in self.calc.md.calculator_data.values() if "collection" in item_data}

        self.calc.huim.new_edit_vars("basic_minion_loop", {
            "setup_cost_limit": {"dtype": str, "display": "Setup Cost Limit", "initial": 0, "options": None, "parsing": self.calc.huim.format_str_to_number},
            "auto_crystal": {"dtype": bool, "display": "Automatic Crystal", "initial": True, "options": None},
            "auto_afkpet": {"dtype": bool, "display": "Automatic AFK Pet", "initial": True, "options": None},
            "markdown_output": {"dtype": bool, "display": "Markdown Output", "initial": True, "options": None}
            }, lambda results: self.basic_minion_loop(results))
        self.calc.huim.new_edit_vars("inferno_minion_loop", {
            "setup_cost_limit": {"dtype": str, "display": "Setup Cost Limit", "initial": 0, "options": None, "parsing": self.calc.huim.format_str_to_number},
            "amount_limit": {"dtype": str, "display": "Minion Amount Limit", "initial": 33, "options": None, "parsing": self.calc.huim.function_composition(int, self.calc.huim.format_str_to_number)},
            "markdown_output": {"dtype": bool, "display": "Markdown Output", "initial": True, "options": None}
            }, lambda results: self.inferno_minion_loop(results))
        self.calc.huim.new_edit_vars("collection_maxing", {
            "collection": {"dtype": str, "display": "Collection", "initial": "Cobblestone", "options": list(collections_list.keys()), "parsing": lambda col: collections_list[col]},
            "collection_amount": {"dtype": str, "display": "Collection amount", "initial": "max", "options": None, "parsing": lambda text: "max" if text.lower() == "max" else self.calc.huim.format_str_to_number(text)},
            "sort_by": {"dtype": str, "display": "Sort By", "initial": "Fastest Time", "options": ["Fastest Time", "Lowest Setup Cost", "Lowest Total Cost"]},
            "time_limit": {"dtype": str, "display": "Time Limit", "initial": 0, "options": None, "parsing": self.calc.huim.format_str_to_number},
            "time_limit_unit": {"dtype": str, "display": "Time Limit Unit", "initial": "Days", "options": self.calc.md.input_options["time_unit"]},
            "setup_cost_limit": {"dtype": str, "display": "Setup Cost Limit", "initial": 0, "options": None, "parsing": self.calc.huim.format_str_to_number},
            "amount_limit": {"dtype": str, "display": "Minion Amount Limit", "initial": 33, "options": None, "parsing": self.calc.huim.function_composition(int, self.calc.huim.format_str_to_number)},
            "markdown_output": {"dtype": bool, "display": "Markdown Output", "initial": True, "options": None}
            }, lambda results: self.collection_maxing(results))
        self.calc.huim.new_edit_vars("partial_setup_cost", {setup_part_key: {"dtype": bool, "display": setup_part_display, "initial": True, "options": None} for setup_part_key, setup_part_display in {"minion": "Minion", "fuel": "Fuel", "hopper": "Hopper", "upgrade1": "Upgrade 1", "upgrade2": "Upgrade 2", "infusion": "Infusion", "free_will": "Free Will", "chest": "Chest", "beacon": "Beacon", "crystal": "Crystal", "postcard": "Postcard", "potato_accessory": "Potato Accessory","pet_exp_boost": "Pet EXP Boost","expshareitem": "EXP Share Item","toucan_attribute": "Toucan Shards","falcon_attribute": "Falcon Shards"}.items()}, lambda results: self.partial_setup_cost(results))
        self.calc.huim.new_edit_vars("calculator_data_debug", {"data_loc": {"dtype": str, "display": "Data Location", "initial": "COBBLESTONE.prices.npc", "options": None}}, self.calculator_data_debug)
        self.calc.huim.new_edit_vars("calculator_variables_debug", {"var_key": {"dtype": str, "display": "Variable Key", "initial": "minion", "options": None}}, self.calculator_variables_debug)
        self.calc.huim.new_edit_vars("manual_harvesting", {"magic_find": {"dtype": str, "display": "Magic Find", "initial": 0, "options": None, "parsing": self.calc.huim.format_str_to_number}}, self.manual_harvesting)

        self.output_order_inputs = {
            "Upgrades: ": { "": {"fuel", "hopper", "upgrade1", "upgrade2", "chest", "beacon", "crystal", "postcard", "infusion", "free_will"}},
            "-# ": ["unique_farming_minions", "custom_upgrade_toggle"],
            "Beacon Info": {"\n> ": ["beacon_fuel", "free_fuel_beacon"]},
            "Inferno Info": {"\n> ": ["inferno_grade", "inferno_distillate", "inferno_eyedrops", "rising_celsius_override"]},
            "afk": {"%\n> ": [["afkpet_rarity", "afkpet"]],
                    " lvl ": {"afkpet_lvl"},
                    "\n> ": ["enchanted_clock", "special_layout", "potato_accessory"]},
            "Wisdoms": {"\n> ": ["combat_wisdom", "mining_wisdom", "farming_wisdom", "fishing_wisdom", "foraging_wisdom", "alchemy_wisdom"]},
            "Mayor Perks": {"\n> ": list(self.calc.md.mayor_perks.keys())},
            "Leveling pet: ": {
                "%": [["levelingpet_rarity", "levelingpet"]],
                "\n> ": ["pet_growth", "falcon_attribute", "pet_exp_boost", "taming", "toucan_attribute", "expshareitem"],
                "%\n> Exp Share Pets: ": [["expsharepet_rarity", "expsharepet"], ["expsharepetslot2_rarity", "expsharepetslot2"], ["expsharepetslot3_rarity", "expsharepetslot3"]]
            },
            "used_pet_prices": None,
            "": {"": ["sell_loc", "bazaar_update_txt", "bazaar_sell_type", "bazaar_buy_type", "bazaar_taxes", "bazaar_flipper", "sell_form"]},
        }

        self.add_ons_data = {
            "Minion Crafting": {"function": self.craft_material_amount, "auto_run": "post"},
            "Crystal and Pet": {"function": lambda: self.calc.load_template("Crystal and Pet"), "auto_run": "pre"},
            "Dragon Pet Source Prices": {"function": self.dragon_source_prices, "auto_run": "pre"},
            "Partial Setup Cost": {"function": self.partial_setup_cost_inputs, "auto_run": "post"},
            "Days to Repay Setup": {"function": self.setup_repay_time, "auto_run": "post"},
            "Basic Minion Loop": {"function": self.basic_minion_loop_inputs, "auto_run": "replace"},
            "Bad Luck Inferno": {"function": self.bad_luck_inferno, "auto_run": "post"},
            "Inferno Minion Loop": {"function": self.inferno_minion_loop_inputs, "auto_run": "replace"},
            "Collection Maxing": {"function": self.collection_maxing_inputs, "auto_run": "replace"},
            "Manual Harvesting": {"function": self.manual_harvesting_inputs, "auto_run": "replace"},
            # "Old Corrupted Frags": {"function": self.old_corrupted_frags, "auto_run": "post"},
            # "Old Enchanted Hopper": {"function": self.old_enchanted_hopper, "auto_run": "post"},
            # "Calculator Data Debug": {"function": self.calculator_data_debug_inputs, "auto_run": "post"},
            # "Calculator Variables Debug": {"function": self.calculator_variables_debug_inputs, "auto_run": "post"},
        }
        return

    def old_corrupted_frags(self):
        # This Add-on is inactive, to turn it back on uncomment the add-on in self.add_ons_data in __init__
        """Outputs the total profit for the old price of Corrupted Fragments"""
        if "CORRUPTED_FRAGMENT" not in self.calc.itemtype_profit.get():
            self.calc.collect_add_on_output("Old Corrupted Frag profit", "Setup does not produce Corrupted Fragments")
            return
        corrupted_frag_profit = self.calc.itemtype_profit.get()["CORRUPTED_FRAGMENT"]
        total_profit = self.calc.total_profit.get()
        self.calc.collect_add_on_output("Old Corrupted Frag profit", f"{self.calc.huim.format_number_to_string(total_profit + 19 * corrupted_frag_profit)}")
        return

    def old_enchanted_hopper(self):
        # This Add-on is inactive, to turn it back on uncomment the add-on in self.add_ons_data in __init__
        """Outputs the total profit for the old sell rate of Enchanted Hoppers"""
        if self.calc.hopper.get() != "Enchanted Hopper" or self.calc.sell_loc.get() != "Hopper":
            self.calc.collect_add_on_output("Old Enchanted Hopper profit", "Setup does not use Enchanted Hoppers")
            return
        profit = self.calc.total_profit.get()
        self.calc.collect_add_on_output("Old Enchanted Hopper profit", f"{self.calc.huim.format_number_to_string(profit * (9 / 7))}")
        return

    def dragon_source_prices(self):
        """Calculates dragon prices for buying from the source"""
        dragon_pet_recipes = {
            "PET_GOLDEN_DRAGON": {
                "COIN": 500000000,
                "ENCHANTED_GOLD_BLOCK": 50,
                "PERFECT_AMETHYST_GEM": 1,
                "PERFECT_JADE_GEM": 1,
                "PERFECT_SAPPHIRE_GEM": 1,
                "PERFECT_AMBER_GEM": 1,
                "PERFECT_TOPAZ_GEM": 1
            },
            "PET_JADE_DRAGON": {
                "COIN": 500000000,
                "STARLYN_PRIZE": 20,
                "FIGSTONE": 64,
                "MANGCORE": 64,
                "HELIXIS": 64,
            },
            "PET_ROSE_DRAGON": {
                "COIN": 500000000,
                "COPPER": 20000,
                "CONDENSED_HELIANTHUS": 5,
                "GLASSCORN": 1,
                "DEVOURER": 1,
                "ALL_IN_ALOE": 1,
                "PHANTOMLEAF": 1,
                "TIMESTALK": 1,
            }
        }
        setup_data = self.calc.huim.mass_get(self.calc.md.id_order, from_ui=True)
        coins_per_copper = []
        for mutation, base_copper in { "ALL_IN_ALOE": 2300, "PHANTOMLEAF": 1500, "ZOMBUD": 500, "FLESHTRAP": 180 }.items():
            coins_per_copper.append((self.calc.get_price(mutation, setup_data, "buy", "bazaar") + base_copper * 2000) / (base_copper * 1.6))
        self.calc.md.calculator_data["COPPER"]["prices"]["custom"] = min(coins_per_copper)

        updated_pets = []
        for pet_slot in ["levelingpet", "expsharepet", "expsharepetslot2", "expsharepetslot3"]:
            if not self.calc.md.has_data_tag(setup_data[pet_slot], ["dragon_pet", "dragon_egg_pet"]):
                continue
            if setup_data[pet_slot] in updated_pets:
                continue
            self.calc.update_pet_price(setup_data[pet_slot], setup_data[pet_slot + "_rarity"])
            updated_pets.append(setup_data[pet_slot])
            dragon_base_id = setup_data[pet_slot].removesuffix("_EGG")
            source_cost = 0
            for item_id, amount in dragon_pet_recipes[dragon_base_id].items():
                source_cost += amount * self.calc.get_price(item_id, setup_data, "buy", "bazaar")
            self.calc.md.calculator_data[setup_data[pet_slot]]["pet_prices"][setup_data[pet_slot + "_rarity"]]["min"] = source_cost
        return

    def bad_luck_inferno(self, setup_data=None, outputs=None, return_value=False):
        """Outputs the profit of the common Hypergolic drops and the price per Inferno Vertex"""
        if setup_data is None:
            setup_data = self.calc.huim.mass_get(["fuel", "inferno_grade", "bazaar_buy_type", "bazaar_sell_type", "bazaar_taxes", "bazaar_flipper", *list(self.calc.md.mayor_perks.keys())])
            outputs = self.calc.huim.mass_get(["total_profit", "itemtype_profit", "harvests"])
        if setup_data["fuel"] != "INFERNO_FUEL":
            self.calc.collect_add_on_output("Bad Luck Inferno", "No Inferno Minion Fuel Found")
            return
        total_profit = outputs["total_profit"]
        if setup_data["inferno_grade"] != "HYPERGOLIC_GABAGOOL":
            if return_value:
                return total_profit
            self.calc.collect_add_on_output("Bad Luck Inferno", "No Hypergolic Items Found")
            return
        item_type_profit = outputs["itemtype_profit"]
        no_rng_profit_average = total_profit - item_type_profit["INFERNO_APEX"] - item_type_profit["REAPER_PEPPER"] - item_type_profit["GABAGOOL_THE_FISH"]
        if return_value:
            return no_rng_profit_average
        prediction_interval_size = 1.96  # for 95% of cases within the interval, https://en.wikipedia.org/wiki/Prediction_interval#Known_mean,_known_variance
        interval_radius_vertex_amount = prediction_interval_size * math.sqrt(outputs["harvests"] * self.calc.md.get_data("INFERNO_FUEL.data.drops.INFERNO_VERTEX") * (1 - self.calc.md.get_data("INFERNO_FUEL.data.drops.INFERNO_VERTEX")))
        per_vertex = self.calc.get_price("INFERNO_VERTEX", setup_data, "sell", "bazaar")
        interval_min = no_rng_profit_average - per_vertex * interval_radius_vertex_amount
        interval_max = no_rng_profit_average + per_vertex * interval_radius_vertex_amount
        self.calc.collect_add_on_output("Bad Luck Inferno Profit", f"average: {self.calc.huim.format_number_to_string(no_rng_profit_average)}, 95% of cases: {self.calc.huim.format_number_to_string(interval_min)} -- {self.calc.huim.format_number_to_string(interval_max)}, average (no Vertexes): {self.calc.huim.format_number_to_string(no_rng_profit_average - item_type_profit["INFERNO_VERTEX"])}")
        return

    def setup_repay_time(self):
        """Outputs the time (in days) it take for a setup to repay itself"""
        setup_data = self.calc.huim.mass_get(["time_seconds", "setupcost", "total_profit"])
        setupcost = setup_data["setupcost"]
        profit = setup_data["total_profit"]
        if profit < 0:
            self.calc.collect_add_on_output("Setup Repay Time", "Negative profit, cannot repay")
            return
        try:
            profitpersecond = profit / setup_data["time_seconds"]
            repay_time_s = setupcost / profitpersecond
        except ZeroDivisionError:
            self.calc.collect_add_on_output("Setup Repay Time", "Division by zero")
            return
        repay_time = np.round(repay_time_s / 86400, 2)
        self.calc.collect_add_on_output("Setup Repay Time", f"{repay_time} Days")
        return

    def basic_minion_loop(self, results):
        setup_data = self.calc.huim.mass_get(self.calc.md.id_order, from_ui=True)
        cost_filter = results["setup_cost_limit"]
        if cost_filter == 0:
            cost_filter = math.inf
        auto_crystal = results["auto_crystal"]
        auto_afkpet = results["auto_afkpet"]
        markdown_output = results["markdown_output"]
        calculated_setup_profits = {}
        calculated_setup_costs = {}
        loop_minion_skip = ["CUSTOM_MINION"]
        loop_minion_smelting = ["IRON_MINION", "GOLD_MINION", "CACTUS_MINION"]
        super_compactor = False
        if setup_data["upgrade1"] in ["SUPER_COMPACTOR_3000", "DWARVEN_COMPACTOR"]:
            super_compactor = True
        if setup_data["upgrade2"] in ["SUPER_COMPACTOR_3000", "DWARVEN_COMPACTOR"]:
            super_compactor = True
            setup_data["upgrade2"] = setup_data["upgrade1"]
            setup_data["upgrade1"] = "SUPER_COMPACTOR_3000"
        
        upgrades = [setup_data["upgrade1"], setup_data["upgrade2"]]
        for loop_minion in self.calc.md.input_options["minion"]:
            if loop_minion in loop_minion_skip:
                continue
            if "CORRUPT_SOIL" in upgrades and not self.calc.md.has_data_tag(loop_minion, "mob_minion"):
                continue
            setup_data["minion"] = loop_minion
            setup_data["miniontier"] = self.calc.md.max_tier_minion(setup_data["minion"])
            if super_compactor:
                if loop_minion in loop_minion_smelting:
                    setup_data["upgrade1"] = "DWARVEN_COMPACTOR"
                else:
                    setup_data["upgrade1"] = "SUPER_COMPACTOR_3000"
            if auto_crystal or auto_afkpet:
                auto_crystal_and_pet = self.calc.md.crystal_and_pet(setup_data["minion"])
            if auto_crystal:
                setup_data["crystal"] = auto_crystal_and_pet["crystal"]
            if auto_afkpet:
                setup_data["afkpet"] = auto_crystal_and_pet["afkpet"]
                setup_data["afkpet_lvl"] = auto_crystal_and_pet["afkpet_lvl"]
            outputs = self.calc.calculate(setup_data=setup_data, return_outputs=True)

            if outputs["setupcost"] < cost_filter:
                calculated_setup_profits[loop_minion] = outputs["total_profit"]
                calculated_setup_costs[loop_minion] = outputs["setupcost"]
        if len(calculated_setup_profits) == 0:
            self.calc.collect_add_on_output("Basic Minion Loop", "No setups pass the cost filter")
            return
        setup_data.update({var_key: (var_data if self.calc.var_dict[var_key].formatting_function is None else self.calc.var_dict[var_key].formatting_function(var_data)) for var_key, var_data in self.calc.decode_id(outputs["calculated_ID"]).items()})
        setup_data["used_pet_prices"] = self.calc.used_pet_prices.formatting_function(outputs["used_pet_prices"])
        setup_data["bazaar_update_txt"] = self.calc.bazaar_update_txt.get()
        text_output_order = deepcopy(self.output_order_inputs)
        if auto_crystal:
            text_output_order["Upgrades: "][""].remove("crystal")
        if auto_afkpet:
            text_output_order["afk"]["%\n> "][0].remove("afkpet")
        output_str = self.calc.text_output(calculation_data=setup_data, output_switches={}, output_order=text_output_order, markdown=markdown_output, to_terminal=False)
        if markdown_output:
            if auto_crystal:
                output_str += "\nAutomatic Crystal: `True`"
            if auto_afkpet:
                output_str += "\nAutomatic AFK Pet: `True`"
            output_str += "\n```"
        else:
            if auto_crystal:
                output_str += "\nAutomatic Crystal: True"
            if auto_afkpet:
                output_str += "\nAutomatic AFK Pet: True"
            output_str += "\n"
        output_str += f"\nMinion: profit, setup cost (limit: {self.calc.huim.format_number_to_string(cost_filter)})"
        for _ in range(10):
            if len(calculated_setup_profits) == 0:
                break
            top_minion = max(calculated_setup_profits, key=calculated_setup_profits.get)
            output_str += "\n" + self.calc.md.get_display(top_minion) + ": " + self.calc.huim.format_number_to_string(calculated_setup_profits[top_minion]) + ", " + self.calc.huim.format_number_to_string(calculated_setup_costs[top_minion])
            del calculated_setup_profits[top_minion]
        if markdown_output:
            output_str += "\n```"
        output_str += "\n"
        if self.calc.output_to_clipboard.get():
            self.calc.clipboard_clear()
            self.calc.clipboard_append(output_str)
        self.calc.huim.logger.info("\n" + output_str)
        self.calc.collect_add_on_output("Basic Minion Loop", "See terminal")
        return


    def inferno_minion_loop(self, results):
        setup_data = self.calc.huim.mass_get(self.calc.md.id_order, from_ui=True)
        calculated_setup_profits = {}
        calculated_setup_bad_luck_profits = {}
        calculated_setup_costs = {}

        cost_filter = results["setup_cost_limit"]
        if cost_filter == 0:
            cost_filter = math.inf
        minion_amount_limit = results["amount_limit"]
        if minion_amount_limit < 1:
            self.calc.collect_add_on_output("Inferno Minion Loop", "Positive minion amount limit is required")
            return
        markdown_output = results["markdown_output"]
        setup_data["minion"] = "INFERNO_MINION"
        setup_data["fuel"] = "INFERNO_FUEL"
        if setup_data["inferno_grade"] == "HYPERGOLIC_GABAGOOL":
            setup_data["chest"] = "XXLARGE_ENCHANTED_CHEST"
        setup_data["rising_celsius_override"] = True

        loop_tiers = range(1, 12)
        loop_amounts = range(1, minion_amount_limit + 1)
        for loop_tier in loop_tiers:
            setup_data["miniontier"] = loop_tier
            for loop_amount in loop_amounts:
                setup_data["amount"] = loop_amount
                outputs = self.calc.calculate(setup_data=setup_data, return_outputs=True)
                bad_luck_profit = self.bad_luck_inferno(setup_data=setup_data, outputs=outputs, return_value=True)
                cost = outputs["setupcost"]
                if cost < cost_filter:
                    calculated_setup_costs[f"{loop_tier}, {loop_amount}"] = cost
                    calculated_setup_profits[f"{loop_tier}, {loop_amount}"] = outputs["total_profit"]
                    calculated_setup_bad_luck_profits[f"{loop_tier}, {loop_amount}"] = bad_luck_profit
        if len(calculated_setup_bad_luck_profits) == 0:
            self.calc.collect_add_on_output("Inferno Minion Loop", "No setups pass the cost filter")
            return
        setup_data.update({var_key: (var_data if self.calc.var_dict[var_key].formatting_function is None else self.calc.var_dict[var_key].formatting_function(var_data)) for var_key, var_data in self.calc.decode_id(outputs["calculated_ID"]).items()})
        setup_data["used_pet_prices"] = self.calc.used_pet_prices.formatting_function(outputs["used_pet_prices"])
        setup_data["bazaar_update_txt"] = self.calc.bazaar_update_txt.get()
        output_str = self.calc.text_output(calculation_data=setup_data, output_switches={}, output_order=self.output_order_inputs, markdown=markdown_output, to_terminal=False)
        if markdown_output:
            output_str += "\n```"
        else:
            output_str += "\n"
        output_str += f"\nTier, Amount (limit: {self.calc.huim.format_number_to_string(minion_amount_limit)}): bad luck profit, setup cost (limit: {self.calc.huim.format_number_to_string(cost_filter)}), true average profit"
        for _ in range(10):
            if len(calculated_setup_bad_luck_profits) == 0:
                break
            top_minion = max(calculated_setup_bad_luck_profits, key=calculated_setup_bad_luck_profits.get)
            output_str += "\n" + top_minion + ": " + self.calc.huim.format_number_to_string(calculated_setup_bad_luck_profits[top_minion]) + ", " + self.calc.huim.format_number_to_string(calculated_setup_costs[top_minion]) + ", " + self.calc.huim.format_number_to_string(calculated_setup_profits[top_minion])
            del calculated_setup_bad_luck_profits[top_minion]
        if markdown_output:
            output_str += "\n```"
        output_str += "\n"
        if self.calc.output_to_clipboard.get():
            self.calc.clipboard_clear()
            self.calc.clipboard_append(output_str)
        self.calc.huim.logger.info("\n" + output_str)
        self.calc.collect_add_on_output("Inferno Minion Loop", "See terminal")
        return

    def basic_minion_loop_inputs(self):
        self.calc.huim.edit_vars("basic_minion_loop")
        return

    def inferno_minion_loop_inputs(self):
        self.calc.huim.edit_vars("inferno_minion_loop")
        return

    def craft_material_amount(self):
        setup_data = self.calc.huim.mass_get(["minion", "miniontier", "amount"])
        materials = self.calc.md.minion_cost_sum(setup_data["minion"], setup_data["miniontier"])
        extra_costs_string = self.calc.extracost.get(True)
        materials_string = ", ".join([f"{amount * setup_data["amount"]} {self.calc.md.get_display(material)}" for material, amount in materials.items() if material in self.calc.md.calculator_data])
        if extra_costs_string != "None":
            materials_string += ", " + extra_costs_string
        self.calc.collect_add_on_output("Minion Crafting Materials", materials_string)
        return

    def collection_maxing_inputs(self):
        self.calc.huim.edit_vars("collection_maxing")
        return

    def collection_maxing(self, results):
        collection = results["collection"]
        display_name = f"{self.calc.md.get_display(collection)} Collection Maxing"
        setup_data = self.calc.huim.mass_get(self.calc.md.id_order, from_ui=True)
        calculated_setup_profits = {}
        calculated_setup_costs = {}
        calculated_collection_max_cost = {}
        calculated_needed_time = {}

        ordering = results["sort_by"]
        ordering_data = {"Fastest Time": calculated_needed_time, "Lowest Setup Cost": calculated_setup_costs, "Lowest Total Cost": calculated_collection_max_cost}[ordering]

        collection_amount = results["collection_amount"]
        if collection_amount == "max":
            collection_amount = self.calc.md.get_data(collection + ".max_collection")
        
        cost_filter = results["setup_cost_limit"]
        time_filter = results["time_limit"]
        if cost_filter == 0:
            cost_filter = math.inf
        if time_filter == 0:
            time_filter = math.inf
        minion_amount_limit = results["amount_limit"]
        if minion_amount_limit < 1:
            self.calc.collect_add_on_output(display_name, "Positive minion amount limit is required")
            return
        markdown_output = results["markdown_output"]
        setup_data["scale_time"] = False
        setup_data["empty_time_unit"] = results["time_limit_unit"]

        # check run
        outputs = self.calc.calculate(setup_data=setup_data, return_outputs=True)
        if collection not in outputs["collections"]:
            self.calc.collect_add_on_output(display_name, f"This setup does not make {self.calc.md.get_display(collection)} Collection")
            return
        
        loop_tiers = range(1, 1 + self.calc.md.max_tier_minion(setup_data["minion"]))
        loop_amounts = range(1, minion_amount_limit + 1)
        for loop_tier in loop_tiers:
            setup_data["miniontier"] = loop_tier
            for loop_amount in loop_amounts:
                setup_data["amount"] = loop_amount
                outputs = self.calc.calculate(setup_data=setup_data, return_outputs=True)
                cost = outputs["setupcost"]
                needed_time_scaling = collection_amount / outputs["collections"][collection]
                needed_time = setup_data["empty_time_amount"] * needed_time_scaling
                if cost < cost_filter and needed_time < time_filter:
                    calculated_setup_costs[f"{loop_tier}, {loop_amount}"] = cost
                    calculated_setup_profits[f"{loop_tier}, {loop_amount}"] = needed_time_scaling * outputs["total_profit"]
                    calculated_collection_max_cost[f"{loop_tier}, {loop_amount}"] = cost - needed_time_scaling * outputs["total_profit"]
                    calculated_needed_time[f"{loop_tier}, {loop_amount}"] = needed_time

        if len(calculated_collection_max_cost) == 0:
            self.calc.collect_add_on_output(display_name, "No setups pass the filters")
            return
        setup_data.update({var_key: (var_data if self.calc.var_dict[var_key].formatting_function is None else self.calc.var_dict[var_key].formatting_function(var_data)) for var_key, var_data in self.calc.decode_id(outputs["calculated_ID"]).items()})
        setup_data["used_pet_prices"] = self.calc.used_pet_prices.formatting_function(outputs["used_pet_prices"])
        setup_data["bazaar_update_txt"] = self.calc.bazaar_update_txt.get()
        if markdown_output:
            output_str = f"\n### {display_name} (Goal: `{self.calc.huim.format_number_to_string(collection_amount)}`)\nMinion: `{self.calc.md.get_display(setup_data["minion"])}`"
        else:
            output_str = f"\n{display_name} (Goal: {self.calc.huim.format_number_to_string(collection_amount)})\nMinion: {self.calc.md.get_display(setup_data["minion"])}"
        output_str += self.calc.text_output(calculation_data=setup_data, output_switches={}, output_order=self.output_order_inputs, markdown=markdown_output, to_terminal=False)
        if markdown_output:
            output_str += "\n```"
        else:
            output_str += "\n"
        output_str += f"\nTier, Amount (limit: {self.calc.huim.format_number_to_string(minion_amount_limit)}): max collection cost, time (limit: {self.calc.huim.format_number_to_string(time_filter)} {setup_data["empty_time_unit"]}), setup cost (limit: {self.calc.huim.format_number_to_string(cost_filter)}), profit"

        for _ in range(10):
            if len(ordering_data) == 0:
                break
            top_minion = min(ordering_data, key=ordering_data.get)
            output_str += "\n" + top_minion + ": " + self.calc.huim.format_number_to_string(calculated_collection_max_cost[top_minion]) + ", " + f"{self.calc.huim.format_number_to_string(calculated_needed_time[top_minion])} {setup_data["empty_time_unit"]}" + ", " + self.calc.huim.format_number_to_string(calculated_setup_costs[top_minion]) + ", " + self.calc.huim.format_number_to_string(calculated_setup_profits[top_minion])
            del ordering_data[top_minion]
        output_str += "\n"
        if markdown_output:
            output_str += "```"
        output_str += f"Ordered by: {ordering}"
        if self.calc.output_to_clipboard.get():
            self.calc.clipboard_clear()
            self.calc.clipboard_append(output_str)
        self.calc.huim.logger.info("\n" + output_str)
        self.calc.collect_add_on_output(display_name, "See terminal")
        return

    def partial_setup_cost_inputs(self):
        self.calc.huim.edit_vars("partial_setup_cost")
        return

    def partial_setup_cost(self, results):
        outputs = self.calc.huim.mass_get(["setupcost_breakdown"])
        partial_cost = 0
        used_parts = []
        for setup_part, state in results.items():
            if state and setup_part in outputs["setupcost_breakdown"]:
                partial_cost += outputs["setupcost_breakdown"][setup_part]
                used_parts.append(self.calc.var_dict[setup_part].get_display())
        if len(used_parts) == 0:
            self.calc.collect_add_on_output("Partial Setup Cost", "No setup parts pass the filter")
            return
        self.calc.collect_add_on_output("Partial Setup Cost", self.calc.huim.format_number_to_string(partial_cost) + " for " + ", ".join(used_parts))
        return

    def calculator_data_debug_inputs(self):
        # This Add-on is inactive, to turn it back on uncomment the add-on in self.add_ons_data in __init__
        self.calc.huim.edit_vars("calculator_data_debug")
        return

    def calculator_data_debug(self, results):
        self.calc.collect_add_on_output("Calculator Data", str(self.calc.md.get_data(results["data_loc"])))
        return

    def calculator_variables_debug_inputs(self):
        # This Add-on is inactive, to turn it back on uncomment the add-on in self.add_ons_data in __init__
        self.calc.huim.edit_vars("calculator_variables_debug")
        return

    def calculator_variables_debug(self, results):
        self.calc.collect_add_on_output("Calculator Variable", f"{self.calc.var_dict[results["var_key"]].get()} ({type(self.calc.var_dict[results["var_key"]].get())}), Formatted: {self.calc.var_dict[results["var_key"]].get(True)} ({type(self.calc.var_dict[results["var_key"]].get(True))})")
        return

    def manual_harvesting_inputs(self):
        self.calc.huim.edit_vars("manual_harvesting")
        return

    def manual_harvesting(self, results):
        magic_find = results["magic_find"]
        setup_data = self.calc.huim.mass_get(self.calc.md.id_order, False, True)

        minion_type = setup_data["minion"]
        minion_tier = setup_data["miniontier"]
        minion_amount = setup_data["amount"]
        minion_fuel = setup_data["fuel"]
        afk_toggle = True
        setup_data["afk"] = True
        clock_override = False
        setup_data["enchanted_clock"] = False

        if self.calc.md.has_data_tag(minion_type, "only_harvests"):
            self.calc.collect_add_on_output("Manual Harvesting", "Cannot manually harvest Fishing Minion")
            return
        
        # create shared lists
        manual_harvesting_notes = [f"Magic Find: {magic_find}"]
        setup_notes = {}
        drops_list = {}
        outputs = {}
        
        if setup_data["custom_upgrade_toggle"]:
            setup_notes["Custom Inputs"] = "Custom Upgrade is active"
        
        # get upgrade info
        upgrades, upgrade_effects = self.calc.get_upgrade_info(minion_fuel, drops_list, setup_data)
        
        # adding up minion speed bonus
        speed_boost = self.calc.get_speed_boosts(minion_type, upgrades, upgrade_effects, afk_toggle, clock_override, setup_data)
        
        # multiply up minion drop bonus
        drop_multiplier = 1
        if self.calc.md.has_data_tag(minion_type, "mob_minion"):
            drop_multiplier *= 1 + magic_find / 100
        
        # AFKing, Special Layouts and Player Harvests influences
        actions_per_harvest = 1
        if minion_type in ["GRAVEL_MINION"]:
            self.calc.add_replacing_effect(upgrade_effects["replacing"], {"GRAVEL": { "FLINT": 1 }}, True)
            manual_harvesting_notes.append("assuming Player is using Flint Shovel")
        if minion_type in ["ICE_MINION"]:
            manual_harvesting_notes.append("assuming Player is using Silk Touch")

        # AFK loot table changes
        self.calc.update_loot_table(minion_type, upgrades, upgrade_effects, afk_toggle, setup_data)

        # calculate final minion speed
        seconds_per_action = self.calc.get_seconds_per_action(minion_type, minion_tier, minion_fuel, speed_boost, setup_data)

        # time calculations
        empty_time_seconds, timeratio, empty_time_str, scaled_time_str = self.calc.get_time_constants(seconds_per_action, actions_per_harvest, setup_data)

        # harvests per time
        harvests_per_time = self.calc.get_harvests_per_time(empty_time_seconds, actions_per_harvest, seconds_per_action, setup_data)
        outputs["harvests"] = minion_amount * harvests_per_time

        # base drops
        self.calc.get_base_drops(drops_list, upgrade_effects, minion_type, harvests_per_time, drop_multiplier)

        # Inferno minion fuel drops  # TODO: confirm that it doesnt apply
        # self.get_inferno_drops(drops_list, upgrades, upgrade_effects, minion_type, minion_tier, minion_fuel, drop_multiplier, harvests_per_time, empty_time_seconds, afk_toggle, setup_data)

        # multiply drops by minion amount
        # all processes as calculated above should be linear with minion amount
        self.calc.huim.deepmultiply(drops_list, minion_amount)

        sell_location, hopper_multiplier = self.calc.get_sell_location(setup_data)
        # Collection
        collections = self.calc.get_collections(drops_list)
        # Coins
        item_profit, per_item_profit, per_item_sell_location = self.calc.get_item_profit(sell_location, hopper_multiplier, drops_list, setup_data)
        # XP
        skill_xp = self.calc.get_skill_xp(drops_list, setup_data)
        if "combat" in skill_xp:
            del skill_xp["combat"]
        
        # Pet leveling
        setup_pets = self.calc.get_pets_levelled(skill_xp, setup_data)
        pet_profit, pet_cost, used_pet_prices = self.calc.get_pet_profit(setup_pets, setup_data)
        
        # calculating beacon and limited fuel cost
        fuel_cost, needed_fuel = self.calc.get_finite_fuel_cost(minion_amount, minion_fuel, empty_time_seconds, setup_data)
        
        # total profit
        total_profit = item_profit + pet_profit - pet_cost - fuel_cost
        
        # Setup cost
        total_cost, extra_cost, free_will_optimal_tier, cost_per_part = self.calc.get_setup_cost(minion_type, minion_tier, minion_amount, minion_fuel, setup_pets, setup_data)
        
        # Construct ID
        setup_ID = self.calc.construct_id(setup_data)
        
        # Get minion notes
        if "notes" in self.calc.md.calculator_data[minion_type]:
            setup_notes.update(self.calc.md.calculator_data[minion_type]["notes"])
        
        # collect outputs
        outputs.update({
            "pet_profit": pet_profit,
            "pet_cost": pet_cost,
            "itemtype_profit": per_item_profit,
            "items": drops_list,
            "collections": collections,
            "item_profit": item_profit,
            "xp": skill_xp,
            "fuelcost": fuel_cost,
            "total_profit": total_profit,
            "fuelamount": needed_fuel,
            "pets_levelled": {pet_slot: setup_pets[pet_slot]["levelled_pets"] for pet_slot in setup_pets.keys()},
            "time_seconds": empty_time_seconds
        })
        
        self.calc.huim.deepmultiply(outputs, timeratio)
        outputs["fuelamount"] = math.ceil(outputs["fuelamount"] / minion_amount) * minion_amount
        outputs.update({
            "available_storage": 0,
            "item_sell_loc": per_item_sell_location,
            "ID_container": [setup_ID],
            "calculated_ID": setup_ID,
            "extracost": extra_cost,
            "setupcost": total_cost,
            "setupcost_breakdown": cost_per_part,
            "filltime": 0,
            "used_storage": 0,
            "empty_time": empty_time_str,
            "scaled_time": scaled_time_str,
            "actiontime": seconds_per_action,
            "notes": setup_notes,
            "used_pet_prices": used_pet_prices,
            "optimal_tier_free_will": free_will_optimal_tier,
        })
        self.calc.huim.mass_set(outputs, False, True)
        self.calc.collect_add_on_output("Manual Harvesting", ", ".join(manual_harvesting_notes))
        return