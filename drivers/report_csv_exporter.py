import csv


def export_csv(rows, filename):

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.writer(f)

        writer.writerow(
            [
                "PDO_V",
                "LOAD_A",
                "PI_W",
                "VO_V",
                "IO_A",
                "PO_W",
                "EFFICIENCY",
                "EFF_PASS",
                "NOLOAD_PASS",
                "FINAL_PASS",
            ]
        )

        for row in rows:

            writer.writerow(
                [
                    row.pdo_voltage,
                    row.load_current,
                    row.input_power,
                    row.output_voltage,
                    row.output_current,
                    row.output_power,
                    row.efficiency,
                    row.efficiency_pass,
                    row.no_load_pass,
                    row.final_pass,
                ]
            )