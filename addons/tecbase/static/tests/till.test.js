import { expect, test } from "@odoo/hoot";
import { animationFrame, queryAllTexts, queryOne } from "@odoo/hoot-dom";
import { contains, mountWithCleanup } from "@web/../tests/web_test_helpers";
import { definePosModels } from "@point_of_sale/../tests/unit/data/generate_model_definitions";
import { createTestProduct, getFilledOrder, setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { CategorySelector } from "@point_of_sale/app/components/category_selector/category_selector";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { initials, itemCount } from "@tecbase/pos/till";

definePosModels();

test("the initials of a name", () => {
    expect(initials("Desk Pad")).toBe("DP");
    expect(initials("marc demo junior")).toBe("MD");
    expect(initials("Bruschetta")).toBe("B");
    expect(initials("Chair (blue)")).toBe("C");
    expect(initials("")).toBe("");
    expect(initials(undefined)).toBe("");
});

test("the item count of an order", async () => {
    const store = await setupPosEnv();
    expect(itemCount(store.addNewOrder())).toBe(0);
    const order = await getFilledOrder(store); // 3 of one product and 2 of another
    expect(itemCount(order)).toBe(5);
    const { template } = createTestProduct(store, { name: "Cheese", price: 10 });
    await store.addLineToOrder({ product_tmpl_id: template, qty: 0.35 }, order); // weighed: one item
    expect(itemCount(order)).toBe(6);
    const combo = { qty: 1 };
    expect(itemCount({ lines: [combo, { qty: 1, combo_parent_id: combo }, { qty: 1, combo_parent_id: combo }] })).toBe(1);
});

/** The register's products with a product "Oak Shelf" of 100 without tax; gives its card's selector. */
async function mountRegister(config = {}) {
    const store = await setupPosEnv();
    Object.assign(store.config, config);
    const { template } = createTestProduct(store, { name: "Oak Shelf", price: 100 });
    template.taxes_id = [];
    const order = store.addNewOrder();
    order.setPricelist(false);
    await mountWithCleanup(ProductScreen, { props: { orderUuid: order.uuid } });
    return { store, order, template, card: `article.product[data-product-id='${template.id}']` };
}

test("a product's card shows the price of the order's price list", async () => {
    const { store, order, card } = await mountRegister();
    expect(`${card} .till-price`).toHaveText(/100.00/);
    order.setPricelist(store.models["product.pricelist"].get(3)); // "Test Pricelist 90%": 90 % off
    await animationFrame();
    expect(`${card} .till-price`).toHaveText(/(^|[^\d])10.00/);
});

test("a product with no picture shows its initials, one with a picture shows the picture", async () => {
    const { template, card } = await mountRegister({ show_product_images: true });
    expect(`${card} .till-art`).toHaveText("OS");
    template.image_128 = "true";
    await animationFrame();
    expect(`${card} .till-art`).toHaveCount(0);
    expect(`${card} .product-img img`).toHaveCount(1);
});

test("with the product pictures off the card shows the name and the price only", async () => {
    const { card } = await mountRegister({ show_product_images: false });
    expect(`${card} .till-art`).toHaveCount(0);
    expect(`${card} .product-img`).toHaveCount(0);
    expect(`${card} .product-name`).toHaveText("Oak Shelf");
    expect(`${card} .till-price`).toHaveText(/100.00/);
});

test("a combo with an empty choice still shows its card", async () => {
    const { store } = await mountRegister();
    const { template } = createTestProduct(store, { name: "Lunch", price: 12, type: "combo" });
    template.combo_ids = [store.models["product.combo"].create({ name: "Drink", combo_item_ids: [], base_price: 2, qty_free: 1, qty_max: 1 })];
    await animationFrame();
    expect(`article.product[data-product-id='${template.id}'] .till-price`).toHaveText(/12.00/);
});

test("All is the first category, and it is chosen at the start", async () => {
    const store = await setupPosEnv();
    await mountWithCleanup(CategorySelector);
    const chosen = () => queryAllTexts(".category-button[aria-pressed=true]");
    expect(queryAllTexts(".category-button")[0]).toBe("All");
    expect(chosen()).toEqual(["All"]);
    await contains(".category-button:eq(1)").click();
    expect(chosen()).toEqual([queryOne(".category-button:eq(1)").textContent.trim()]);
    await contains(".category-button:contains(All)").click();
    expect(chosen()).toEqual(["All"]);
    expect(store.selectedCategory).toBe(undefined);
});
