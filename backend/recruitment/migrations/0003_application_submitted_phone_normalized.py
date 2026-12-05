import re

from django.db import migrations, models


def backfill_submitted_phone_normalized(apps, schema_editor):
    application_model = apps.get_model("recruitment", "Application")
    for application in application_model.objects.only("pk", "submitted_phone").iterator():
        digits = re.sub(r"\D", "", application.submitted_phone or "")
        if not 7 <= len(digits) <= 15:
            raise RuntimeError(
                "Cannot backfill submitted_phone_normalized: an existing application "
                "does not contain 7 to 15 phone digits after formatting is removed."
            )
        application_model.objects.filter(pk=application.pk).update(
            submitted_phone_normalized=f"+{digits}"
        )


class Migration(migrations.Migration):

    dependencies = [
        ("recruitment", "0002_remove_application_application_exactly_one_resume_source_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="applicant",
            name="phone_normalized",
            field=models.CharField(max_length=16),
        ),
        migrations.AddField(
            model_name="application",
            name="submitted_phone_normalized",
            field=models.CharField(default="", max_length=16),
            preserve_default=False,
        ),
        migrations.RunPython(backfill_submitted_phone_normalized, migrations.RunPython.noop),
    ]
