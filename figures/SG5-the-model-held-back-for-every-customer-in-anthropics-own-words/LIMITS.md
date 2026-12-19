# Limits: base rate first, then what cuts against the cards, each in the page's own words

| # | what | in the page's own words (or the table) | where |
|---|---|---|---|
| 1 | Base rate | The Dec. 18 page is one page by one officer of the company (Sam McCandlish, Co-Founder and Responsible Scaling Officer); the steps are as that page and Anthropic's own launch page and post print them. Nothing here measures what the limits do to a customer's work. | record/quotes.tsv |
| 2 | The blocks are visible and there is a fallback | Any blocks will be visible to the user, and when they're applied, users can continue blocked work on an earlier Claude model. | S3 / L1 |
| 3 | The June safeguard was changed | We quickly updated it to visibly fall back to an earlier model (and the @ClaudeDevs post of 2026-06-11: "Starting this week, flagged requests will visibly fall back to Opus 4.8") | S1c, S1x |
| 4 | The page counts a cost to itself | they come with commercial costs: they stop us from serving use cases that customers value. | L2 |
| 5 | Not all AI research | We aren't blocking all AI research. Most reinforcement learning (RL) and kernel work won't be blocked on our next Opus model | L3, L8 |
| 6 | Its reason for the two tiers | When our models help us find a compute multiplier, we can guard it, test the models we build with it, and slow down if we need to. When a released model helps someone else find one, we can't do any of that. | L4, L5 |
| 7 | Its reason for all users | The blocks will apply to all users by default, partly because we often can't tell who's behind a request, and partly because compute multipliers spread quickly. | L7 |
| 8 | It asks for the same rules for everyone, itself included | we support laws that would apply to every frontier developer, including us, with waiting periods of perhaps 60–90 days and government power to block training runs or model releases. | L6 |
| 9 | The launch page of Nov. 9, 2026 says how the training change was made | during the model's training, we took steps to limit advances in the specific research capabilities that could most directly accelerate AI development. Fable 5.2 and Claude Mythos 5.2 perform at about the level of Opus 5.5. We do not alter these capabilities as the model is being served to users (that is, at inference time). | S2L, S2L2, S2L3 |
| 10 | The Terms reserve a general right to change the Services | 8 of 23 versions (the Consumer Terms) reserve a right to "modify, suspend, or discontinue the Services"; the cards do not say the rules are silent on change. What no version mentions: "internal research model", "research model", "pretraining", "LLM research", "AI research", "slow how quickly", "weaken", "train publicly released models". | tables/reserved_rights.tsv; tables/terms_in_every_version.tsv |
| 11 | Step 3 is announced, not yet in force | Starting with our next Opus model, we'll block work on LLM pretraining data, tokenizers, model architectures, optimizers, and scaling, at all model sizes. The blocks start with a model not yet released on 2026-12-18. | S3a |
| 12 | A ceiling, not a cut | The ceiling sentence speaks of advancing "beyond" Opus 5.5 in this area; it does not say the training change made a released model worse than an earlier one at it. | C1 |

What this entry does not do: it counts no accounts closed under the rules, does not treat a product limit as a rule of conduct, and does not say why the company acted beyond what its page says of itself.
