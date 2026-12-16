import { Ionicons } from '@expo/vector-icons';
import { Image } from 'expo-image';
import { useState } from 'react';
import { FlatList, Modal, Pressable, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useTheme } from '@/theme';

import { Button } from './Button';

export type GalleryPhoto = { id: number; image: string; is_cover?: boolean };

type Props = {
  photos: GalleryPhoto[];
  onAdd?: () => void;
  adding?: boolean;
  onSetCover?: (photo: GalleryPhoto) => void;
  onDelete?: (photo: GalleryPhoto) => void;
  size?: number;
};

/** Poziomy pasek miniatur + podgląd pełnoekranowy z akcjami (okładka, usuń). */
export function PhotoGallery({ photos, onAdd, adding, onSetCover, onDelete, size = 96 }: Props) {
  const { colors, spacing, radius, typography } = useTheme();
  const [selected, setSelected] = useState<GalleryPhoto | null>(null);

  const current = selected ? (photos.find((p) => p.id === selected.id) ?? null) : null;

  return (
    <View style={{ gap: spacing.sm }}>
      <FlatList
        horizontal
        showsHorizontalScrollIndicator={false}
        data={photos}
        keyExtractor={(photo) => String(photo.id)}
        contentContainerStyle={{ gap: spacing.sm }}
        ListFooterComponent={
          onAdd ? (
            <Pressable
              onPress={onAdd}
              disabled={adding}
              accessibilityRole="button"
              accessibilityLabel="Dodaj zdjęcie"
              style={{
                width: size,
                height: size,
                borderRadius: radius.md,
                borderWidth: 1,
                borderStyle: 'dashed',
                borderColor: colors.border,
                alignItems: 'center',
                justifyContent: 'center',
                opacity: adding ? 0.5 : 1,
              }}
            >
              <Ionicons name={adding ? 'cloud-upload-outline' : 'camera-outline'} size={28} color={colors.textMuted} />
              <Text style={[typography.caption, { color: colors.textMuted }]}>{adding ? 'Wysyłanie…' : 'Dodaj'}</Text>
            </Pressable>
          ) : undefined
        }
        renderItem={({ item }) => (
          <Pressable onPress={() => setSelected(item)} accessibilityRole="imagebutton" accessibilityLabel="Powiększ zdjęcie">
            <Image
              source={{ uri: item.image }}
              style={{ width: size, height: size, borderRadius: radius.md, backgroundColor: colors.surfaceAlt }}
              contentFit="cover"
            />
            {item.is_cover ? (
              <View
                style={{
                  position: 'absolute',
                  left: 4,
                  bottom: 4,
                  backgroundColor: colors.accent,
                  borderRadius: radius.sm,
                  paddingHorizontal: 6,
                }}
              >
                <Text style={[typography.caption, { color: colors.accentText }]}>okładka</Text>
              </View>
            ) : null}
          </Pressable>
        )}
      />

      <Modal visible={!!current} transparent animationType="fade" onRequestClose={() => setSelected(null)}>
        <SafeAreaView style={{ flex: 1, backgroundColor: colors.overlay, padding: spacing.lg, gap: spacing.lg }}>
          {current ? (
            <>
              <Image source={{ uri: current.image }} style={{ flex: 1 }} contentFit="contain" />
              <View style={{ flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap', justifyContent: 'center' }}>
                {onSetCover && !current.is_cover ? (
                  <Button
                    title="Ustaw jako okładkę"
                    variant="secondary"
                    onPress={() => {
                      onSetCover(current);
                      setSelected(null);
                    }}
                  />
                ) : null}
                {onDelete ? (
                  <Button
                    title="Usuń"
                    variant="danger"
                    onPress={() => {
                      onDelete(current);
                      setSelected(null);
                    }}
                  />
                ) : null}
                <Button title="Zamknij" variant="secondary" onPress={() => setSelected(null)} />
              </View>
            </>
          ) : null}
        </SafeAreaView>
      </Modal>
    </View>
  );
}
