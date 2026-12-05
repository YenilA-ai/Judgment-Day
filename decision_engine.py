class DecisionEngine:
    def __init__(self):
        self.decision_history = []
        self.evaluation_data = {}

    def _initialise_agent(self, agent_name):
        if agent_name not in self.evaluation_data:
            self.evaluation_data[agent_name] = {
                "total_decisions": 0,
                "total_score": 0,
                "action_counts": {},
                "metrics": {}
            }

    def select_action(self, agent_name, options):
        if not options:
            return None

        valid_options = [
            option for option in options
            if isinstance(option, dict)
            and "action" in option
            and isinstance(option.get("score"), (int, float))
        ]

        if not valid_options:
            return None

        selected = max(
            valid_options,
            key=lambda option: option["score"]
        )

        decision = {
            "agent": agent_name,
            "action": selected["action"],
            "score": selected["score"],
            "reason": selected.get("reason", "Highest utility")
        }

        self.decision_history.append(decision)

        self._initialise_agent(agent_name)

        data = self.evaluation_data[agent_name]
        data["total_decisions"] += 1
        data["total_score"] += selected["score"]

        action = selected["action"]
        data["action_counts"][action] = (
            data["action_counts"].get(action, 0) + 1
        )

        return decision

    def record_metric(self, agent_name, metric_name, value):
        if not isinstance(value, (int, float)):
            return False

        self._initialise_agent(agent_name)

        metrics = self.evaluation_data[agent_name]["metrics"]

        if metric_name not in metrics:
            metrics[metric_name] = {
                "total": 0,
                "count": 0
            }

        metrics[metric_name]["total"] += value
        metrics[metric_name]["count"] += 1

        return True

    def get_last_decision(self, agent_name):
        for decision in reversed(self.decision_history):
            if decision["agent"] == agent_name:
                return decision

        return None

    def get_evaluation_summary(self, agent_name):
        data = self.evaluation_data.get(agent_name)

        if data is None:
            return None

        total_decisions = data["total_decisions"]

        average_score = (
            data["total_score"] / total_decisions
            if total_decisions > 0 else 0
        )

        metric_summary = {}

        for name, values in data["metrics"].items():
            count = values["count"]

            metric_summary[name] = (
                values["total"] / count if count > 0 else 0
            )

        return {
            "agent": agent_name,
            "total_decisions": total_decisions,
            "average_score": round(average_score, 2),
            "action_counts": data["action_counts"].copy(),
            "metrics": metric_summary
        }

    def get_all_evaluation_summaries(self):
        return {
            agent_name: self.get_evaluation_summary(agent_name)
            for agent_name in self.evaluation_data
        }

    def clear_history(self):
        self.decision_history.clear()
        self.evaluation_data.clear()
