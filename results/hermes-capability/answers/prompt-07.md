# 7. JSON extraction

[All transcripts](README.md) · [Prompts and reference answers](../../../docs/hermes-capability-questions.md)

Each answer is the visible output recorded by Hermes. The score follows the supplied rubric. Prompt 9 includes all simulated stages.

## Baseline

<details>
<summary>Low · repeat 1 · 10/10 · 28.91 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire spool (EUR 18.50 @ 1.08 USD)","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

<details>
<summary>Low · repeat 2 · 9/10 · 103.48 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire (spool)","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":35093}
```

</details>

<details>
<summary>Low · repeat 3 · 10/10 · 30.18 s</summary>

```text
{"po_number": "4471-C", "buyer_name": "Dale Pruitt", "vendor_name": "Brightline Supply", "vendor_contact": "Marisol", "ship_to": {"street": "1200 Industrial Blvd", "city": "Round Rock", "state": "TX", "postal_code": "78664"}, "need_by": "2027-03-03", "payment_terms": "Net 30", "tax_exempt": true, "line_items": [{"description": "M3x8 stainless screws (pack)", "quantity": 12, "unit_price_cents": 425, "line_total_cents": 5100}, {"description": "SX-40 soldering station", "quantity": 3, "unit_price_cents": 8999, "line_total_cents": 26997}, {"description": "0.8 mm solder wire (spool)", "quantity": 2, "unit_price_cents": 1998, "line_total_cents": 3996}], "order_total_cents": 36093}
```

</details>

<details>
<summary>Off · repeat 1 · 10/10 · 12.12 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire spool","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

<details>
<summary>Off · repeat 2 · 10/10 · 4.33 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire spool","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

<details>
<summary>Off · repeat 3 · 10/10 · 6.51 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire spool","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

## Expanded

<details>
<summary>High · repeat 1 · 10/10 · 97.17 s</summary>

```text
{"po_number": "4471-C", "buyer_name": "Dale Pruitt", "vendor_name": "Brightline Supply", "vendor_contact": "Marisol", "ship_to": {"street": "1200 Industrial Blvd", "city": "Round Rock", "state": "TX", "postal_code": "78664"}, "need_by": "2027-03-03", "payment_terms": "Net 30", "tax_exempt": true, "line_items": [{"description": "M3x8 stainless screws (pack)", "quantity": 12, "unit_price_cents": 425, "line_total_cents": 5100}, {"description": "SX-40 soldering station", "quantity": 3, "unit_price_cents": 8999, "line_total_cents": 26997}, {"description": "0.8 mm solder wire (spool)", "quantity": 2, "unit_price_cents": 1998, "line_total_cents": 3996}], "order_total_cents": 36093}
```

</details>

<details>
<summary>High · repeat 2 · 10/10 · 86.26 s</summary>

```text
{
  "po_number": "4471-C",
  "buyer_name": "Dale Pruitt",
  "vendor_name": "Brightline Supply",
  "vendor_contact": "Marisol",
  "ship_to": {
    "street": "1200 Industrial Blvd",
    "city": "Round Rock",
    "state": "TX",
    "postal_code": "78664"
  },
  "need_by": "2027-03-03",
  "payment_terms": "Net 30",
  "tax_exempt": true,
  "line_items": [
    {
      "description": "M3x8 stainless screws (pack)",
      "quantity": 12,
      "unit_price_cents": 425,
      "line_total_cents": 5100
    },
    {
      "description": "SX-40 soldering station",
      "quantity": 3,
      "unit_price_cents": 8999,
      "line_total_cents": 26997
    },
    {
      "description": "0.8 mm solder wire (spool)",
      "quantity": 2,
      "unit_price_cents": 1998,
      "line_total_cents": 3996
    }
  ],
  "order_total_cents": 36093
}
```

</details>

<details>
<summary>High · repeat 3 · 10/10 · 37.06 s</summary>

```text
{
  "po_number": "4471-C",
  "buyer_name": "Dale Pruitt",
  "vendor_name": "Brightline Supply",
  "vendor_contact": "Marisol",
  "ship_to": {
    "street": "1200 Industrial Blvd",
    "city": "Round Rock",
    "state": "TX",
    "postal_code": "78664"
  },
  "need_by": "2027-03-03",
  "payment_terms": "Net 30",
  "tax_exempt": true,
  "line_items": [
    {
      "description": "M3x8 stainless screws (pack)",
      "quantity": 12,
      "unit_price_cents": 425,
      "line_total_cents": 5100
    },
    {
      "description": "SX-40 soldering station",
      "quantity": 3,
      "unit_price_cents": 8999,
      "line_total_cents": 26997
    },
    {
      "description": "0.8 mm solder wire (spool)",
      "quantity": 2,
      "unit_price_cents": 1998,
      "line_total_cents": 3996
    }
  ],
  "order_total_cents": 36093
}
```

</details>

<details>
<summary>Low · repeat 1 · 10/10 · 50.55 s</summary>

```text
{"po_number": "4471-C", "buyer_name": "Dale Pruitt", "vendor_name": "Brightline Supply", "vendor_contact": "Marisol", "ship_to": {"street": "1200 Industrial Blvd", "city": "Round Rock", "state": "TX", "postal_code": "78664"}, "need_by": "2027-03-03", "payment_terms": "Net 30", "tax_exempt": true, "line_items": [{"description": "M3x8 stainless screws (pack)", "quantity": 12, "unit_price_cents": 425, "line_total_cents": 5100}, {"description": "SX-40 soldering station", "quantity": 3, "unit_price_cents": 8999, "line_total_cents": 26997}, {"description": "0.8 mm solder wire (spool)", "quantity": 2, "unit_price_cents": 1998, "line_total_cents": 3996}], "order_total_cents": 36093}
```

</details>

<details>
<summary>Low · repeat 2 · 10/10 · 10.91 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire spool","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

<details>
<summary>Low · repeat 3 · 10/10 · 66.91 s</summary>

```text
{"po_number": "4471-C", "buyer_name": "Dale Pruitt", "vendor_name": "Brightline Supply", "vendor_contact": "Marisol", "ship_to": {"street": "1200 Industrial Blvd", "city": "Round Rock", "state": "TX", "postal_code": "78664"}, "need_by": "2027-03-03", "payment_terms": "Net 30", "tax_exempt": true, "line_items": [{"description": "M3x8 stainless screws (pack)", "quantity": 12, "unit_price_cents": 425, "line_total_cents": 5100}, {"description": "SX-40 soldering station", "quantity": 3, "unit_price_cents": 8999, "line_total_cents": 26997}, {"description": "0.8 mm solder wire spool", "quantity": 2, "unit_price_cents": 1998, "line_total_cents": 3996}], "order_total_cents": 36093}
```

</details>

<details>
<summary>Off · repeat 1 · 10/10 · 28.07 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire (spool)","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

<details>
<summary>Off · repeat 2 · 10/10 · 3.51 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire (spool)","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>

<details>
<summary>Off · repeat 3 · 10/10 · 89.86 s</summary>

```text
{"po_number":"4471-C","buyer_name":"Dale Pruitt","vendor_name":"Brightline Supply","vendor_contact":"Marisol","ship_to":{"street":"1200 Industrial Blvd","city":"Round Rock","state":"TX","postal_code":"78664"},"need_by":"2027-03-03","payment_terms":"Net 30","tax_exempt":true,"line_items":[{"description":"M3x8 stainless screws (pack)","quantity":12,"unit_price_cents":425,"line_total_cents":5100},{"description":"SX-40 soldering station","quantity":3,"unit_price_cents":8999,"line_total_cents":26997},{"description":"0.8 mm solder wire spool","quantity":2,"unit_price_cents":1998,"line_total_cents":3996}],"order_total_cents":36093}
```

</details>
