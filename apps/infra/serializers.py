from rest_framework import serializers

from .models import Command, ProjectInfra, Renewal


class CommandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Command
        fields = ['id', 'label', 'command']


class ProjectInfraSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='client.display_name', read_only=True)
    commands = CommandSerializer(many=True, read_only=True)
    health = serializers.CharField(read_only=True)
    ssl_days_left = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProjectInfra
        # NOTE: credentials are deliberately NOT exposed through the API.
        fields = ['id', 'client', 'client_name', 'project', 'name', 'site_url', 'server_ip', 'ssh_user',
                  'ssh_port', 'provider', 'server_path', 'local_path', 'github_url', 'db_engine', 'db_name',
                  'db_user', 'db_host', 'notes', 'monitor_enabled', 'last_status', 'last_checked_at',
                  'last_response_ms', 'ssl_expires_at', 'ssl_days_left', 'health', 'commands']
        read_only_fields = ['last_status', 'last_checked_at', 'last_response_ms', 'ssl_expires_at']


class RenewalSerializer(serializers.ModelSerializer):
    days_left = serializers.IntegerField(read_only=True)

    class Meta:
        model = Renewal
        fields = ['id', 'kind', 'title', 'client', 'infra', 'expiry_date', 'days_left', 'cost',
                  'billed_to_client', 'cycle_months', 'auto_renew', 'is_active', 'notes']
