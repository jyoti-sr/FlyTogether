from django.db import migrations


def mark_existing_profiles_email_verified(apps, schema_editor):
    UserProfile = apps.get_model("journeys", "UserProfile")
    UserProfile.objects.update(email_verified=True)


class Migration(migrations.Migration):
    dependencies = [
        ("journeys", "0010_alter_userprofile_languages"),
    ]

    operations = [
        migrations.RunPython(mark_existing_profiles_email_verified, migrations.RunPython.noop),
    ]
