import { Component, useState, useSubEnv } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";
import { ListRenderer } from "@web/views/list/list_renderer";

const KEY_SEPARATOR = "/";

export class UnbuildHierarchyListRenderer extends ListRenderer {
    static rowsTemplate = "mrp_unbuild_multilevel.UnbuildHierarchyRows";

    setup() {
        super.setup();
        this.hierarchyState = useState({ collapsed: {} });
        useSubEnv({
            unbuildHierarchy: {
                isCollapsed: (key) => Boolean(this.hierarchyState.collapsed[key]),
                toggle: (key) => {
                    this.hierarchyState.collapsed[key] = !this.hierarchyState.collapsed[key];
                },
            },
        });
    }

    get hierarchyRecords() {
        // onchange appends new lines at the end; display them in tree order
        return [...this.props.list.records].sort(
            (r1, r2) => (r1.data.sequence || 0) - (r2.data.sequence || 0)
        );
    }

    getRowClass(record) {
        const classNames = [super.getRowClass(record), "o_unbuild_ml_row"];
        const parts = (record.data.key || "").split(KEY_SEPARATOR);
        for (let i = 1; i < parts.length; i++) {
            if (this.hierarchyState.collapsed[parts.slice(0, i).join(KEY_SEPARATOR)]) {
                classNames.push("d-none");
                break;
            }
        }
        if (record.data.component_type === "semi") {
            classNames.push("o_unbuild_ml_semi");
        }
        return classNames.join(" ");
    }
}

export class UnbuildHierarchyOne2Many extends X2ManyField {
    static components = { ...X2ManyField.components, ListRenderer: UnbuildHierarchyListRenderer };
}

export const unbuildHierarchyOne2Many = {
    ...x2ManyField,
    component: UnbuildHierarchyOne2Many,
};

registry.category("fields").add("unbuild_hierarchy_one2many", unbuildHierarchyOne2Many);

export class UnbuildHierarchyProduct extends Component {
    static template = "mrp_unbuild_multilevel.UnbuildHierarchyProduct";
    static props = { ...standardFieldProps };

    get data() {
        return this.props.record.data;
    }

    get indent() {
        return Math.max((this.data.level || 1) - 1, 0) * 1.5;
    }

    get hasChildren() {
        return this.data.component_type === "semi" && this.data.disassembly_action === "disassemble";
    }

    get isCollapsed() {
        return Boolean(this.env.unbuildHierarchy?.isCollapsed(this.data.key));
    }

    get productName() {
        const value = this.data[this.props.name];
        if (!value) {
            return "";
        }
        return Array.isArray(value) ? value[1] : value.display_name;
    }

    onToggle() {
        this.env.unbuildHierarchy?.toggle(this.data.key);
    }
}

registry.category("fields").add("unbuild_hierarchy_product", {
    component: UnbuildHierarchyProduct,
    supportedTypes: ["many2one"],
    fieldDependencies: [
        { name: "key", type: "char" },
        { name: "level", type: "integer" },
        { name: "component_type", type: "selection" },
        { name: "disassembly_action", type: "selection" },
    ],
});

export class UnbuildDisassembleField extends Component {
    static template = "mrp_unbuild_multilevel.UnbuildDisassembleField";
    static props = { ...standardFieldProps };

    get checked() {
        return Boolean(this.props.record.data[this.props.name]);
    }

    get label() {
        return this.props.record.fields[this.props.name].string || "";
    }

    onChange(ev) {
        const checked = ev.target.checked;
        // write the canonical selection too, so the hierarchy onchange sees
        // the new action even if the boolean inverse has not run yet
        this.props.record.update({
            [this.props.name]: checked,
            disassembly_action: checked ? "disassemble" : "keep",
        });
    }
}

registry.category("fields").add("unbuild_disassemble", {
    component: UnbuildDisassembleField,
    supportedTypes: ["boolean"],
    fieldDependencies: [
        { name: "disassembly_action", type: "selection" },
    ],
});
