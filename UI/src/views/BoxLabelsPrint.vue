<template>
  <v-container fluid class="pa-3 print-page">
    <div class="no-print">
      <PageHeader
        title="Print Box Labels (A4)"
        subtitle="Select storage boxes to generate printable A4 QR code sheets sized in inches."
        :back-to="{ name: 'Boxes' }"
        back-label="Back to Boxes"
      >
        <template #actions>
          <v-btn
            color="primary"
            prepend-icon="mdi-printer"
            :disabled="!renderedLabels.length"
            @click="printSheet"
          >
            Print A4 ({{ renderedLabels.length }} labels)
          </v-btn>
        </template>
      </PageHeader>

      <v-card elevation="0" class="pa-3 mb-3">
        <v-row dense align="center">
          <v-col cols="12" md="5">
            <v-autocomplete
              v-model="selectedIds"
              :items="boxes"
              item-title="box_label"
              item-value="box_id"
              label="Storage boxes"
              placeholder="Select boxes to print"
              multiple
              chips
              closable-chips
              clearable
              hide-details
            >
              <template #item="{ props: itemProps, item }">
                <v-list-item v-bind="itemProps" :subtitle="`${item.raw.box_code || '—'} · ${item.raw.box_size || 'Std'}`" />
              </template>
            </v-autocomplete>
          </v-col>
          <v-col cols="4" sm="2">
            <v-text-field
              v-model.number="labelWidthIn"
              type="number"
              step="0.1"
              min="0.75"
              max="7"
              label="Width (in)"
              hide-details
            />
          </v-col>
          <v-col cols="4" sm="2">
            <v-text-field
              v-model.number="labelHeightIn"
              type="number"
              step="0.1"
              min="0.5"
              max="5"
              label="Height (in)"
              hide-details
            />
          </v-col>
          <v-col cols="4" sm="1">
            <v-text-field
              v-model.number="copies"
              type="number"
              min="1"
              max="10"
              label="Copies"
              hide-details
            />
          </v-col>
          <v-col cols="12" sm="2" class="d-flex ga-2 justify-end">
            <v-btn variant="outlined" size="small" @click="selectAll">All</v-btn>
            <v-btn variant="outlined" size="small" @click="selectedIds = []">Clear</v-btn>
          </v-col>
        </v-row>
      </v-card>
    </div>

    <div v-if="!renderedLabels.length" class="no-print">
      <EmptyState
        icon="mdi-qrcode"
        title="No boxes selected"
        description="Pick one or more storage boxes above to preview the A4 sheet."
      />
    </div>

    <div v-else class="a4-sheet-preview">
      <div class="label-grid">
        <div
          v-for="(lbl, idx) in renderedLabels"
          :key="`${lbl.box_id}-${idx}`"
          class="qr-label"
          :style="labelStyle"
        >
          <img
            v-if="lbl.qrDataUrl"
            :src="lbl.qrDataUrl"
            :alt="`QR code for ${lbl.box_label}`"
            class="qr-label__img"
            :style="qrImgStyle"
          />
          <div class="qr-label__meta" :style="textStyle">
            <div class="qr-label__code">{{ lbl.box_code || `BOX-${lbl.box_id}` }}</div>
            <div class="qr-label__name">{{ lbl.box_label }}</div>
            <div v-if="lbl.box_size" class="qr-label__size">{{ lbl.box_size }}</div>
          </div>
        </div>
      </div>
    </div>
  </v-container>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import QRCode from 'qrcode'
import { useBoxStore } from '@/stores/boxStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import EmptyState from '@/components/ui/EmptyState.vue'

const boxStore = useBoxStore()

// Legacy Appsmith defaults (Input1Copy = 3 in, LabelHeight = 1 in, 2 copies per box)
const labelWidthIn = ref(3)
const labelHeightIn = ref(1)
const copies = ref(2)
const selectedIds = ref([])
const qrCache = ref({})

const boxes = computed(() => boxStore.boxes || [])

const safeW = computed(() => Math.min(Math.max(Number(labelWidthIn.value) || 3, 0.75), 7))
const safeH = computed(() => Math.min(Math.max(Number(labelHeightIn.value) || 1, 0.5), 5))
const safeCopies = computed(() => Math.min(Math.max(Math.floor(Number(copies.value) || 1), 1), 10))
const qrSizeIn = computed(() => Math.min(safeW.value, safeH.value) * 0.85)
const fontSizePt = computed(() => Math.min(safeW.value, safeH.value) * 10)

const labelStyle = computed(() => ({
  width: `${safeW.value}in`,
  height: `${safeH.value}in`,
  padding: '0.075in',
}))

const qrImgStyle = computed(() => ({
  width: `${qrSizeIn.value}in`,
  height: `${qrSizeIn.value}in`,
}))

const textStyle = computed(() => ({
  fontSize: `${fontSizePt.value}pt`,
}))

const renderedLabels = computed(() => {
  const chosen = boxes.value.filter((b) => selectedIds.value.includes(b.box_id))
  const out = []
  for (const box of chosen) {
    for (let i = 0; i < safeCopies.value; i++) {
      out.push({ ...box, qrDataUrl: qrCache.value[box.box_id] || '' })
    }
  }
  return out
})

const ensureQrCodes = async () => {
  for (const id of selectedIds.value) {
    if (qrCache.value[id]) continue
    try {
      qrCache.value[id] = await QRCode.toDataURL(String(id), {
        margin: 0,
        width: 300,
        errorCorrectionLevel: 'M',
      })
    } catch (err) {
      console.error('Failed to generate QR code for box', id, err)
    }
  }
}

watch(selectedIds, ensureQrCodes, { deep: true })

const selectAll = () => {
  selectedIds.value = boxes.value.map((b) => b.box_id)
}

const printSheet = () => window.print()

onMounted(async () => {
  await boxStore.fetchBoxes({ page: 1, page_size: 200 })
})
</script>

<style scoped>
.a4-sheet-preview {
  background: #ffffff;
  color: #09090b;
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
  padding: 0.5in;
  max-width: 8.27in;
  min-height: 11.69in;
  margin: 0 auto;
}

.label-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 0.1in;
  align-content: flex-start;
}

.qr-label {
  display: flex;
  align-items: center;
  gap: 0.1in;
  border: 1px solid #09090b;
  background: #ffffff;
  color: #09090b;
  box-sizing: border-box;
  overflow: hidden;
  page-break-inside: avoid;
  break-inside: avoid;
}

.qr-label__img {
  flex-shrink: 0;
  object-fit: contain;
  image-rendering: pixelated;
}

.qr-label__meta {
  min-width: 0;
  flex: 1;
  line-height: 1.2;
  overflow: hidden;
}

.qr-label__code {
  font-weight: 700;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.qr-label__name {
  font-weight: 500;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.qr-label__size {
  font-size: 0.75em;
  color: #52525b;
  margin-top: 2px;
}

@page {
  size: A4;
  margin: 0.5in;
}

@media print {
  .no-print {
    display: none !important;
  }

  .print-page {
    padding: 0 !important;
    background: #ffffff !important;
  }

  .a4-sheet-preview {
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    max-width: none !important;
    min-height: 0 !important;
    margin: 0 !important;
  }
}
</style>
