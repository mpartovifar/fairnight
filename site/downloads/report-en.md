# Madrid Nightly Price Helper: Project Report

**English** | [Español](report-es.md) | [Deutsch](report-de.md)

*A business summary. Technical details are in the technical slides of the presentation and the notebooks.*

## Summary

- **The problem:** someone renting out an apartment on Airbnb for the first time has no idea what to charge. A price set by feeling is often too high (no bookings) or too low (money left on the table).
- **What we built:** a tool that suggests a nightly price, and a typical range, for a small studio or one-bedroom apartment (up to 2 guests) in central Madrid, within about a 20-minute walk of Puerta del Sol.
- **How good it is:** on listings it had never seen, the suggestion is off by about **33 EUR per night** on average. Guessing the typical price of the neighbourhood is off by 36 EUR. So the tool is about **8% more accurate**: a real but modest improvement.
- **How to read it:** as a reasonable region, not an exact price. The typical range is about 120 EUR wide.
- **What it is not:** it does not cover other cities or outer districts, and it does not guarantee bookings.

## The problem

A first-time host has no market knowledge. Two mistakes are common:

| Mistake | Consequence |
|---|---|
| Price too high | The calendar stays empty |
| Price too low | Guests book, but income is lost |

Experienced hosts learn by trial and error over months. A new host would like a market reference before publishing the listing.

## Who it helps and how

The tool is for **first-time hosts** of small apartments in the centre of Madrid. A host describes the apartment (neighbourhood, studio or one bedroom, beds, bathrooms, minimum nights and the amenities offered) and receives a suggested price and a range.

Typical uses:
- setting the opening price of a new listing;
- checking a price chosen by gut feeling against the market;
- seeing how listings with a dishwasher or an elevator are priced.

The business goal is fewer empty nights and less money left on the table, with decisions based on data instead of feelings.

## What we did

- **Data:** public Airbnb listings for Madrid (Inside Airbnb, CC BY 4.0; 23,109 listings, collected 17 September 2026), plus metro station locations from OpenStreetMap.
- **Who the tool learns from:** 1,209 small apartments that are close to the centre, that were booked in the last year and that guests rated 4 stars or higher. We want the tool to learn from prices that work, not from empty or neglected listings.
- **What we left out on purpose:** reviews and host history. A new host has none, so a tool that relied on them would not work for the person it is meant for.
- **How we tested it:** we held back about one listing in five (242 listings) and never showed it to the tool while it was being built. All accuracy figures below come from those unseen listings.
- **Fairness:** we considered rating neighbourhoods by who lives there and decided **not** to. That would be profiling by origin and it is not a valid measure of safety or quality.

## What we found in the market

These are patterns in past listings. They show association, not cause.

- The typical price for these apartments is about **163 EUR per night**.
- **Neighbourhood matters:** about 151 EUR in Embajadores against about 175 EUR in Cortes.
- **Studios** are cheaper than one-bedroom apartments (about 154 EUR against 166 EUR).
- Listings with a **dishwasher** or an **elevator** are priced about 35 EUR and 22 EUR higher. They probably signal a better or renovated building, so adding one does not necessarily raise your price.
- **Better-rated listings charge more** (about 142, 158 and 176 EUR from the lowest to the highest rating group), and more expensive listings are booked slightly less often.

## How accurate is it

| | Average error per night |
|---|---|
| Naive guess (typical price of the neighbourhood) | 36 EUR |
| Our tool | 33 EUR |

- The improvement is about 3 EUR per night. It is statistically reliable, but small.
- The typical range is about 120 EUR wide (110 EUR for modest apartments, 126 EUR for large ones). About 8 in 10 listings fell inside it.
- The tool tends to overestimate cheap listings and underestimate expensive ones, because much of the price depends on things it cannot see: photos, finishes, the exact street and the host's service.
- Several modelling approaches performed about the same. We chose one by testing it on the training data before looking at the unseen listings.

## The demo

The Streamlit demo is available in English, Spanish and German. Three examples from the real tool:

| Scenario | Result |
|---|---|
| Studio in Embajadores, Wi-Fi and kitchen | 148 EUR (range 95 to 213 EUR) |
| Same, plus dishwasher and elevator | 192 EUR (range 140 to 257 EUR) |
| "Somewhere else in Madrid" | No price: "the model does not cover this area" |

The refusal in the third case is deliberate. The tool only gives a price where it has evidence.

## Business value and feasibility

- **Cost:** built by one person with open data and open-source software, with no licence cost. It runs on a laptop. Putting it online is possible but has not been tested.
- **Illustration of the value:** each 10 EUR of mispricing on about 180 booked nights is about 1,800 EUR a year. This is an illustration only. **We did not measure how far first-time hosts' own guesses are off**, so we cannot state the real saving.
- **Privacy and explainability:** the tool uses only listing characteristics, no personal data, and it can show which factors matter most.

## Limits and risks

- **Coverage:** central Madrid only, about 1.3 km from Puerta del Sol.
- **Data:** about 970 listings used for learning, one snapshot (September 2026), and quoted prices rather than prices actually paid.
- **Accuracy:** modest. The tool is a market reference, not a promise.
- **Missing information:** photos, review text and the exact street are not used.
- **Price quotes:** some prices in the data are quotes for stays of up to two weeks, which can carry a discount.
- **Translations:** the Spanish and German texts should be reviewed by a native speaker before they are used publicly.

## Next steps

1. Extend to other cities and outer districts, with their own data.
2. Refresh the data every quarter so prices follow the market.
3. Add quality signals such as finishes and listing text; photos only with the permission of the rights holders.
4. Predict how often a listing will be booked, not only its price.
5. Measure how far first-time hosts' own price guesses are off, to quantify the real benefit.

## A research direction

Beyond the product, one question stands out: **can the typical range be made more trustworthy?** The range now follows the predicted price, a little narrower for cheap and wider for expensive apartments, but the gain is small because the model explains little of the price. A natural next step is intervals fitted per segment (conformal prediction), and a test of whether it still holds on later months and in another city such as Barcelona. That would turn "it works for central Madrid in September 2026" into evidence about how far it can be trusted. This is future work; photos of the apartments could add the quality the tool cannot see today, but only with the permission of the rights holders.

## Where to find more

- `README.md`: the short summary; `readme_detailed.md`: how to run the project and the demo.
- `docs/`: one presentation (business and technical) in three languages.
- `notebooks/`: data sources, exploratory analysis, and training and evaluation, with all figures behind this report.
