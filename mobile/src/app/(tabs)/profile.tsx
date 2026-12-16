import { useRouter } from 'expo-router';
import { Alert, Pressable, Text, View } from 'react-native';

import { errorMessage } from '@/api/errors';
import { useAuth } from '@/auth/AuthProvider';
import { Avatar } from '@/components/Avatar';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { confirm } from '@/components/ConfirmDialog';
import { LoadingView } from '@/components/LoadingView';
import { Screen } from '@/components/Screen';
import { pickImage } from '@/hooks/useImagePicker';
import { useProfile } from '@/hooks/useProfile';
import { useTheme } from '@/theme';

export default function ProfileScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const { logout, logoutAll } = useAuth();
  const { user, changeAvatar, resend } = useProfile();

  if (!user) return <LoadingView />;

  const onChangeAvatar = async () => {
    const image = await pickImage();
    if (!image) return;
    changeAvatar.mutate(image, { onError: (e) => Alert.alert('Nie udało się zmienić awatara', errorMessage(e)) });
  };

  const onResend = () =>
    resend.mutate(undefined, {
      onSuccess: () => Alert.alert('Wysłano', 'Wysłaliśmy ponownie wiadomość z linkiem weryfikacyjnym.'),
      onError: (e) => Alert.alert('Błąd', errorMessage(e)),
    });

  const onLogoutAll = async () => {
    if (
      await confirm({
        title: 'Wylogować ze wszystkich urządzeń?',
        message: 'Zostaniesz wylogowany także na tym urządzeniu.',
        confirmLabel: 'Wyloguj wszędzie',
        destructive: true,
      })
    ) {
      await logoutAll();
    }
  };

  return (
    <Screen scroll>
      <View style={{ alignItems: 'center', gap: spacing.sm }}>
        <Pressable onPress={onChangeAvatar} accessibilityRole="button" accessibilityLabel="Zmień awatar">
          <Avatar uri={user.avatar} size={104} />
        </Pressable>
        <Button
          title={changeAvatar.isPending ? 'Wysyłanie…' : 'Zmień awatar'}
          variant="ghost"
          small
          disabled={changeAvatar.isPending}
          onPress={onChangeAvatar}
        />
        <Text style={[typography.title, { color: colors.text }]}>{user.display_name || user.username}</Text>
        <Text style={[typography.body, { color: colors.textMuted }]}>@{user.username}</Text>
      </View>

      <Card>
        <Text style={[typography.label, { color: colors.textMuted }]}>O mnie</Text>
        <Text style={[typography.body, { color: colors.text }]}>{user.bio || 'Brak opisu.'}</Text>
      </Card>

      <Card>
        <Text style={[typography.label, { color: colors.textMuted }]}>E-mail</Text>
        <Text style={[typography.body, { color: colors.text }]}>{user.email}</Text>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md, flexWrap: 'wrap' }}>
          <Text
            style={[typography.label, { color: user.is_email_verified ? colors.success : colors.warning }]}
          >
            {user.is_email_verified ? 'Adres potwierdzony' : 'Adres niepotwierdzony'}
          </Text>
          {!user.is_email_verified ? (
            <Button title="Wyślij ponownie" variant="secondary" small onPress={onResend} loading={resend.isPending} />
          ) : null}
        </View>
      </Card>

      <Button title="Edytuj profil" variant="secondary" onPress={() => router.push('/profile-edit')} />
      <Button title="Zmień hasło" variant="secondary" onPress={() => router.push('/change-password')} />
      <Button title="Wyloguj" onPress={() => void logout()} />
      <Button title="Wyloguj ze wszystkich urządzeń" variant="danger" onPress={onLogoutAll} />
    </Screen>
  );
}
