<script setup lang="ts">
import { Dumbbell } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

const props = withDefaults(
  defineProps<{
    eyebrow?: string
    title: string
    subtitle: string
    width?: 'md' | 'lg'
  }>(),
  {
    eyebrow: 'Личный кабинет',
    width: 'md',
  },
)

const panelWidthClass = computed(() => (props.width === 'lg' ? 'max-w-lg' : 'max-w-md'))
</script>

<template>
  <div class="min-h-dvh bg-white">
    <a
      href="#auth-main"
      class="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-xl focus:bg-white focus:px-4 focus:py-3 focus:text-sm focus:font-semibold focus:text-brand-700 focus:shadow-card"
    >
      Перейти к содержимому
    </a>

    <main
      id="auth-main"
      tabindex="-1"
      class="flex min-h-dvh flex-col scroll-mt-20 focus:outline-none"
    >
      <div class="flex flex-1 items-center justify-center px-4 py-10 sm:px-6">
        <div :class="['w-full', panelWidthClass]">
          <RouterLink to="/login" class="inline-flex min-h-11 items-center gap-3">
            <span
              class="grid size-11 place-items-center rounded-2xl bg-brand-600 text-white shadow-lg shadow-brand-600/20"
            >
              <Dumbbell :size="22" aria-hidden="true" />
            </span>
            <span>
              <span class="block text-sm font-semibold tracking-wide text-slate-900"
                >СпортКлуб</span
              >
              <span class="block text-xs text-slate-500">Информационная система</span>
            </span>
          </RouterLink>

          <div class="mt-10">
            <p class="text-xs font-semibold uppercase tracking-[0.2em] text-brand-700">
              {{ eyebrow }}
            </p>
            <h1 class="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {{ title }}
            </h1>
            <p class="mt-2 text-sm leading-6 text-slate-600">{{ subtitle }}</p>

            <div class="mt-7">
              <slot />
            </div>

            <div v-if="$slots.footer" class="mt-6 text-sm text-slate-600">
              <slot name="footer" />
            </div>
          </div>
        </div>
      </div>

      <footer class="px-4 pb-6 text-center text-xs text-slate-400 sm:px-6">
        Информационная система спортивного клуба
      </footer>
    </main>
  </div>
</template>
