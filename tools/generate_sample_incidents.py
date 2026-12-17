import argparse
import sys

sys.path.insert(0, "tools")
import servicenow_cmdb as sn


INCIDENT_SCENARIOS = [
    {
        "title": "Catalog service unavailable",
        "ci": "cmdb-catalog-service",
        "table": "cmdb_ci_appl",
        "description": (
            "Simulated application scenario for demonstration purposes. "
            "The Catalog API is reported as unavailable. "
            "Investigate application health, pod status and service logs."
        ),
        "impact": "2",
        "urgency": "1",
    },
    {
        "title": "Orders service experiencing elevated API errors",
        "ci": "cmdb-orders-service",
        "table": "cmdb_ci_appl",
        "description": (
            "Simulated application scenario for demonstration purposes. "
            "The Orders API is experiencing elevated error responses. "
            "Investigate application logs and Catalog service dependencies."
        ),
        "impact": "2",
        "urgency": "2",
    },
    {
        "title": "Gateway backend connectivity failure",
        "ci": "cmdb-gateway-service",
        "table": "cmdb_ci_appl",
        "description": (
            "Simulated application scenario for demonstration purposes. "
            "The API Gateway is unable to communicate reliably with backend "
            "services. Investigate routing and backend connectivity."
        ),
        "impact": "2",
        "urgency": "1",
    },
    {
        "title": "Frontend application unavailable",
        "ci": "cmdb-frontend-service",
        "table": "cmdb_ci_appl",
        "description": (
            "Simulated application scenario for demonstration purposes. "
            "The customer-facing frontend is unavailable. "
            "Investigate frontend health and Gateway connectivity."
        ),
        "impact": "2",
        "urgency": "2",
    },
    {
        "title": "Catalog database connection timeout",
        "ci": "catalog-db",
        "table": "cmdb_ci_db_instance",
        "description": (
            "Simulated infrastructure scenario for demonstration purposes. "
            "Connections to the Catalog database are timing out. "
            "Investigate database availability and connection settings."
        ),
        "impact": "2",
        "urgency": "1",
    },
    {
        "title": "Orders database connection failure",
        "ci": "orders-db",
        "table": "cmdb_ci_db_instance",
        "description": (
            "Simulated infrastructure scenario for demonstration purposes. "
            "The Orders service is unable to establish database connections. "
            "Investigate database availability and connectivity."
        ),
        "impact": "2",
        "urgency": "2",
    },
]


def get_reference_records():
    records = {
        "caller": sn.find_one(
            "sys_user", "user_name=admin", fields="sys_id,name"
        ),
        "engineer": sn.find_one(
            "sys_user", "user_name=demo.engineer", fields="sys_id,name"
        ),
        "group": sn.find_one(
            "sys_user_group",
            "name=Application Support",
            fields="sys_id,name",
        ),
        "service": sn.find_one(
            "cmdb_ci_service",
            "name=Cmdb Demo Shop",
            fields="sys_id,name",
        ),
    }

    missing = [key for key, value in records.items() if not value]
    if missing:
        raise RuntimeError(
            "Missing required ServiceNow records: " + ", ".join(missing)
        )

    # Verify that the assigned engineer belongs to the assignment group.
    membership = sn.find_one(
        "sys_user_grmember",
        f"user={records['engineer']['sys_id']}"
        f"^group={records['group']['sys_id']}",
        fields="sys_id",
    )

    if not membership:
        raise RuntimeError(
            "Demo Engineer is not a member of Application Support."
        )

    return records


def get_ci_sys_id(scenario):
    ci = sn.find_one(
        scenario["table"],
        f"name={scenario['ci']}",
        fields="sys_id,name",
    )

    if not ci:
        raise RuntimeError(
            f"Configuration Item not found: {scenario['ci']}"
        )

    return ci["sys_id"]


def build_payload(scenario, ci_id, refs):
    return {
        "caller_id": refs["caller"]["sys_id"],
        "business_service": refs["service"]["sys_id"],
        "cmdb_ci": ci_id,
        "assignment_group": refs["group"]["sys_id"],
        "assigned_to": refs["engineer"]["sys_id"],
        "short_description": scenario["title"],
        "description": scenario["description"],
        "impact": scenario["impact"],
        "urgency": scenario["urgency"],
    }


def process_incident(scenario, refs, dry_run=False):
    ci_id = get_ci_sys_id(scenario)

    existing = sn.find_one(
        "incident",
        f"active=true^cmdb_ci={ci_id}"
        f"^short_description={scenario['title']}",
        fields="sys_id,number",
    )

    payload = build_payload(scenario, ci_id, refs)

    if dry_run:
        action = "UPDATE" if existing else "CREATE"
        number = existing.get("number") if existing else "new record"
        print(f"[DRY RUN] {action}: {number} - {scenario['title']}")
        return

    if existing:
        response = sn.session.patch(
            f"{sn.table_url('incident')}/{existing['sys_id']}",
            json=payload,
            timeout=sn.TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()["result"]
        print(f"[UPDATED] {result.get('number')} - {scenario['title']}")
    else:
        response = sn.session.post(
            sn.table_url("incident"),
            json=payload,
            timeout=sn.TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()["result"]
        print(f"[CREATED] {result.get('number')} - {scenario['title']}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate and maintain demonstration incidents"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview updates and creations without changing records",
    )
    args = parser.parse_args()

    sn.require_config()

    print("\nServiceNow Incident Management")
    print("--------------------------------")

    refs = get_reference_records()

    print("Caller: System Administrator")
    print("Service: Cmdb Demo Shop")
    print("Assignment group: Application Support")
    print("Assigned to: Demo Engineer\n")

    for scenario in INCIDENT_SCENARIOS:
        try:
            process_incident(scenario, refs, args.dry_run)
        except Exception as error:
            print(
                f"[ERROR] {scenario['title']}: {error}",
                file=sys.stderr,
            )

    print("--------------------------------")
    print("Incident processing finished.\n")


if __name__ == "__main__":
    main()
