<template>
	<!-- On a small screen only the icon is shown, so that the actions of a page fit on one line; the label stays
	     for screen readers and as a tooltip. -->
	<NcButton
		v-bind="$attrs"
		:text="isMobile ? undefined : label"
		:aria-label="isMobile ? label : undefined"
		:title="isMobile ? label : undefined">
		<template #icon>
			<slot name="icon" />
		</template>
	</NcButton>
</template>

<script setup>
import NcButton from '@nextcloud/vue/components/NcButton'
import { useIsMobile } from '@nextcloud/vue/composables/useIsMobile'

defineOptions({ inheritAttrs: false })
defineProps({
	label: { type: String, required: true },
})

const isMobile = useIsMobile()
</script>
