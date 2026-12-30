# Implementation: homebuilding operations and price scenarios

The production pipeline and decision SQL are retained in [schema.sql](data_and_model/schema.sql), [reporting.sql](data_and_model/reporting.sql) and [pricing.sql](data_and_model/pricing.sql). The data is a fictional, current-cutoff backlog and multi-year settlement model. No historical backlog trend is inferred from the single current backlog snapshot.

## Source versus reporting grain

| Source entity | Grain / purpose |
|---|---|
| lot, community, market | One home/lot with planned start, actual start, settlement and regional segmentation |
| lot_option | One product option/area row per lot |
| planned_backlog | One non-started lot option estimate |
| started_estimate | One work item for started-lot estimate, quantity and installation status basis |
| delivery, installation | Individual quantity events for a work item, rolled up independently through the report date |
| install_schedule | Scheduled date where one exists for a work item |
| ledger | One posted cost entry at lot, phase, category, component; may remain unallocated |

The Power BI import model uses dim_lot and dim_scope as shared dimensions with four independent facts; do not connect facts directly. See [final relationship details and DAX](powerbi/README.md).

## SQL transformations

| View | Grain | Decision / guardrail |
|---|---|---|
| dim_lot, dim_scope | Lot and phase/category | Shared filter dimensions for segmentation. |
| fact_planned_demand | Non-started lot option | Planned quantity and estimate for the current backlog cutoff. |
| open_work_internal | Started work item | Preaggregate delivery and installation separately before joining; calculate remaining quantity and material readiness using only events at or before report date. |
| fact_install_readiness | Unfinished work item | Assign due status and priority; maintain missing schedule instead of assigning an artificial overdue date. |
| settled_cost_cents | Lot, scope and component | Stack estimate and posted amounts with UNION ALL; preserve estimate-only and actual-only buckets, credits and unallocated posts. |
| fact_settled_cost | Lot, scope and component | Derive posted minus estimate variance and settlement year in dollars. |
| forecast_buy_lines | Planned lot option required within 90 days | Forecast buying date ten days before planned start, floored at report date. |
| price_scenario_inputs | Forecast option × alternative scenario | Match incumbent award and contract price by SKU, region and effective date; match only quotes valid at forecast order date, recorded by report cutoff and after scenario effective date. Rank qualifying quotes deterministically. |
| price_scenario_cents | Same forecast option × scenario | Select current price or quote by policy and decision flag; calculate cost and savings using identical forecast quantities in integer cents. |
| fact_price_scenarios | Same scenario-option grain, report friendly | Add supplier names and dollar fields for current, quoted and scenario prices, decision, baseline/scenario costs and signed savings. |

## RFQ assessment

Baseline uses current regional incumbent terms. ALL applies a valid quote when available; FAVORABLE applies only a valid quote lower than the incumbent. Missing coverage, before-effective-date orders and unquoted products retain current terms. Alternatives are compared, never added together.

For FL-102, the [decision query](data_and_model/example_queries.sql) compares equal forecast quantities. Current-material cost is $188,875.70; switching all modeled regions to Clear Glen yields $4,416.92 modeled savings, whereas retaining the lower Midwest incumbent and switching only favorable regions yields $7,904.69. These figures do not include switching costs or actual company savings.

Run [generate_and_validate.py](data_and_model/generate_and_validate.py), then [add_and_validate_pricing.py](data_and_model/add_and_validate_pricing.py), in a scratch copy to recreate 27 baseline and 16 price-scenario checks. The [report-specific checks](data_and_model/REPORT_CHECKS.txt), [pricing checks](data_and_model/PRICE_REPORT_CHECKS.txt) and [visual bindings](powerbi/visual_bindings.md) connect the SQL artifacts to the final report.
